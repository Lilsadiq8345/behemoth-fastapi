from contextlib import asynccontextmanager

import jwt
import logfire
import redis.asyncio as redis
from anyio import to_thread
from fastapi import Depends, FastAPI, Request, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import ORJSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.depends import RateLimiter
from secure import Secure


from app.common.mongodb_dependencies import get_db
from app.core.mongodb_mock import connect_to_mongo, close_mongo_connection
from app.common.exceptions import (
    BadGatewayError,
    CustomHTTPException,
    InternalServerError,
)
from app.core.handlers import (
    bad_gateway_error_exception_handler,
    base_exception_handler,
    custom_http_exception_handler,
    http_exception_handler,
    internal_server_error_exception_handler,
    request_validation_exception_handler,
)
from app.core.settings import get_settings
from app.core.tags import RouteTags
from app.sample_module.apis import router as sample_router
from app.users.apis import router as users_router
from app.events.apis import router as events_router
from app.admin.apis import router as admin_router

import utils.transport
import utils.session
# Globals
tags = RouteTags()
settings = get_settings()
secure_headers = Secure.with_default_headers()
# constants
REQ_RATE = 3  # Number of requests
REQ_RATE_TIME = 1  # Number of seconds


# Lifespan (startup, shutdown)
@asynccontextmanager
async def lifespan(_: FastAPI):
    """This is the startup and shutdown code for the FastAPI application."""
    # Startup code
    print("Starting Server...")

    # Connect to MongoDB
    await connect_to_mongo()
    print("Connected to MongoDB")

    # Bigger Threadpool i.e you send a bunch of requests it will handle a max of 1000 at a time, the default is 40 # pylint: disable=line-too-long
    limiter = to_thread.current_default_thread_limiter()
    limiter.total_tokens = 1000

    if settings.REDIS_BROKER_URL:
        print("Setting up rate limiter with Redis")
        try:
            redis_connection = redis.from_url(
                settings.REDIS_BROKER_URL, encoding="utf-8", decode_responses=True
            )
            await FastAPILimiter.init(redis_connection)
        except Exception as e:
            print(f"Failed to initialize Redis rate limiter: {e}")
            print("Continuing without rate limiting...")
    else:
        print("No Redis URL provided - rate limiting disabled")

    # Shutdown Code
    yield
    print("Shutting Down Server...")
    await close_mongo_connection()


app = FastAPI(
    title="Behemoth FastAPI",
    lifespan=lifespan,
    default_response_class=ORJSONResponse,
    docs_url="/" if settings.DEBUG else None,
    contact={
        "name": "Custom Logo API",
        "url": "http://localhost:8000/static/logo.svg",
        "email": "admin@customlogo.com",
    },
)

# Allowed Origins
origins = ["*"]

# Middlewares
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(
    GZipMiddleware,
    minimum_size=5000,  # Minimum size of the response before it is compressed in bytes
)


@app.middleware("http")
async def add_security_headers(request, call_next):
    """
    Middle wire for adding security headers
    """
    response = await call_next(request)
    await secure_headers.set_headers_async(response)
    return response


# Exception Handlers
app.add_exception_handler(Exception, base_exception_handler)
app.add_exception_handler(RequestValidationError, request_validation_exception_handler)  # type: ignore
app.add_exception_handler(InternalServerError, internal_server_error_exception_handler)  # type: ignore
app.add_exception_handler(BadGatewayError, bad_gateway_error_exception_handler)  # type: ignore
app.add_exception_handler(CustomHTTPException, custom_http_exception_handler)  # type: ignore
app.add_exception_handler(HTTPException, http_exception_handler)  # type: ignore


# Logfire Config
if settings.LOGFIRE_TOKEN:
    logfire.configure(
        token=settings.LOGFIRE_TOKEN, environment="dev" if settings.DEBUG else "prod"
    )
    logfire.instrument_fastapi(app)
    # logfire.instrument_asyncpg()  # Removed - was for PostgreSQL only


# Healthcheck
@app.get("/health", include_in_schema=False)
async def health(db=Depends(get_db)):
    """App Healthcheck"""
    return {"status": "Ok!", "database": "MongoDB", "logo_url": "/static/logo.svg"}


# Rate limit identifier per user (JWT sub) or fallback to IP
async def rate_limit_identifier(request: Request) -> str:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        try:
            payload = jwt.decode(
                token,
                key=settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM],
                options={"verify_aud": False},
            )
            sub = payload.get("sub")
            if sub:
                return f"user:{sub}"
        except jwt.PyJWTError:
            pass
    # Fallback to client host
    client_host = request.client.host if request.client else "anonymous"
    return f"ip:{client_host}"


# Helper function to get rate limiter dependencies
def get_rate_limiter_deps(times: int, seconds: int):
    """Get rate limiter dependencies if Redis is available"""
    # Check settings dynamically to allow test environment changes
    current_settings = get_settings()
    if current_settings.REDIS_BROKER_URL:
        return [
            Depends(
                RateLimiter(
                    times=times, seconds=seconds, identifier=rate_limit_identifier
                )
            )
        ]
    return []


# Routers
app.include_router(
    sample_router,
    tags=[tags.SAMPLE],
    dependencies=get_rate_limiter_deps(REQ_RATE, REQ_RATE_TIME),
)

app.include_router(
    users_router,
    dependencies=get_rate_limiter_deps(100, 3600),
)

app.include_router(
    events_router,
    dependencies=get_rate_limiter_deps(100, 3600),
)

app.include_router(
    admin_router,
    dependencies=get_rate_limiter_deps(50, 3600),
)

# Mount static files for logo and assets
app.mount("/static", StaticFiles(directory="app/static"), name="static")
