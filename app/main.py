from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html, get_swagger_ui_oauth2_redirect_html
from fastapi.openapi.utils import get_openapi
from fastapi.responses import ORJSONResponse
from starlette.exceptions import HTTPException

from app.server.config import config
from app.server.handler.error_handler import http_exception_handler, validation_exception_handler
from app.server.logger.custom_logger import logger
from app.server.middlewares.exceptions import ExceptionHandlerMiddleware
from app.server.middlewares.request_gzip import GzipRoute
from app.server.middlewares.tracker import RequestsTrackerMiddleware

# from app.server.routes.admin import router as ADMIN_ROUTER
from app.server.routes.auth_manager import forgot_password_router as FORGOT_PASSWORD_ROUTER
from app.server.routes.auth_manager import permissions_router as PERMISSIONS_ROUTER
from app.server.routes.auth_manager import sign_in_router as SIGN_IN_ROUTER
from app.server.routes.auth_manager import sign_up_router as SIGN_UP_ROUTER
from app.server.routes.client_onboarding import router as CLIENT_ONBOARDING_ROUTER
from app.server.routes.client_onboarding_v2 import router as CLIENT_ONBOARDING_ROUTER_V2
from app.server.routes.company_industry import router as COMPANY_INDUSTRY_ROUTER

# from app.server.routes.currency import router as CURRENCY_ROUTER
# from app.server.routes.dispute_type import router as DISPUTE_TYPE_ROUTER
from app.server.routes.education_institutes import router as EDUCATION_INSTITUTE_ROUTER
from app.server.routes.expertise import router as EXPERTISE_ROUTER
from app.server.routes.fcm import fcm_router as FCM_ROUTER
from app.server.routes.features import router as FEATURES
from app.server.routes.file_upload import router as FILE_UPLOAD_ROUTER
from app.server.routes.invitations import router as INVITATION_ROUTER
from app.server.routes.languages import router as LANGUAGE_DATA_ROUTER
from app.server.routes.legal import router as LEGAL_ROUTER
from app.server.routes.location import router as LOCATION_DATA_ROUTER
from app.server.routes.notifications import router as NOTIFICATIONS_ROUTER
from app.server.routes.org_admin.cohort import router as COHORT_ROUTER
from app.server.routes.org_admin.cohort_users import router as COHORT_USERS_ROUTER
from app.server.routes.org_admin.departments import router as DEPARTMENTS_ROUTER
from app.server.routes.org_admin.invitations import router as ORGANISATION_INVITATION_ROUTER
from app.server.routes.org_admin.organisation import router as ORGANIZATION_ROUTER
from app.server.routes.org_admin.talent import router as TALENT_ROUTER
from app.server.routes.org_admin.user import router as ORGANISATION_USER_ROUTER

# from app.server.routes.project_area import router as PROJECT_AREA_ROUTER
# from app.server.routes.rating_tags import router as RATINGS_TAGS_ROUTER
# from app.server.routes.referrals import router as REFERRALS_ROUTER
# from app.server.routes.requests import router as REQUESTS_ROUTER
from app.server.routes.requests import router_v2 as REQUESTS_ROUTER_V2
from app.server.routes.services import router as SERVICES_ROUTER

# from app.server.routes.social_auth import router as SOCIAL_AUTH_ROUTER
from app.server.routes.static_role import router as ROLES_ROUTER

# from app.server.routes.support_request import router as SUPPORT_REQUEST_ROUTER
from app.server.routes.support_request_v2 import router as SUPPORT_REQUEST_V2_ROUTER
from app.server.routes.talent_onboarding import router as TALENT_ONBOARDING_ROUTER

# from app.server.routes.team import router as TEAM_ROUTER
# from app.server.routes.team_member import router as TEAM_MEMBER_ROUTER
from app.server.routes.timezone import router as TIMEZONE_ROUTER
from app.server.routes.user import router as USER_ROUTER
from app.server.utils import date_utils, mongo_utils
from app.server.utils.token_util import authorize_docs

# from app.server.routes.preferences import router as PREFERENCES_ROUTER


app = FastAPI(
    docs_url=None,
    redoc_url=None,
    root_path=config.PROXY_API_PREFIX,
    title=config.APP_TITLE,
    version=config.APP_VERSION,
    swagger_ui_parameters={'defaultModelsExpandDepth': -1},
    default_response_class=ORJSONResponse,
)

GZIP_REQUEST_ROUTE = APIRouter(route_class=GzipRoute)

# add routes
app.include_router(GZIP_REQUEST_ROUTE)
app.include_router(SIGN_UP_ROUTER, tags=['Sign Up Flow'], prefix='/api/v1')
app.include_router(SIGN_IN_ROUTER, tags=['Sign In Flow'], prefix='/api/v1')
# app.include_router(SOCIAL_AUTH_ROUTER, tags=['Social Sign Up / Sign In Flow'], prefix='/api/v1')
app.include_router(FORGOT_PASSWORD_ROUTER, tags=['Forgot Password Flow'], prefix='/api/v1')
app.include_router(FILE_UPLOAD_ROUTER, tags=['File Upload'], prefix='/api/v1')
app.include_router(USER_ROUTER, tags=['User'], prefix='/api/v1')
app.include_router(TALENT_ONBOARDING_ROUTER, tags=['Talent Onboarding Flow'], prefix='/api/v1')
app.include_router(CLIENT_ONBOARDING_ROUTER, tags=['Client Onboarding Flow'], prefix='/api/v1')
# app.include_router(TEAM_ROUTER, tags=['Team'], prefix='/api/v1')
# app.include_router(TEAM_MEMBER_ROUTER, tags=['Team Member'], prefix='/api/v1')
# app.include_router(PREFERENCES_ROUTER, tags=['Preferences'], prefix='/api/v1')
app.include_router(INVITATION_ROUTER, tags=['Invitation Flow'], prefix='/api/v1')
# app.include_router(REQUESTS_ROUTER, tags=['Requests'], prefix='/api/v1')
# app.include_router(REFERRALS_ROUTER, tags=['Referrals'], prefix='/api/v1')
app.include_router(FCM_ROUTER, tags=['FCM Flow'], prefix='/api/v1')
app.include_router(LOCATION_DATA_ROUTER, tags=['Location Data'], prefix='/api/v1/static')
app.include_router(LANGUAGE_DATA_ROUTER, tags=['Language Data'], prefix='/api/v1/static')
# app.include_router(SUPPORT_REQUEST_ROUTER, tags=['Support Request APIs'], prefix='/api/v1')
app.include_router(SUPPORT_REQUEST_V2_ROUTER, tags=['Support Request APIs V2'], prefix='/api/v2')
app.include_router(EDUCATION_INSTITUTE_ROUTER, tags=['Education & Institute Data'], prefix='/api/v1/static')
app.include_router(EXPERTISE_ROUTER, tags=['Expertise Data'], prefix='/api/v1/static')
app.include_router(TIMEZONE_ROUTER, tags=['Timezone Data'], prefix='/api/v1/static')
# app.include_router(CURRENCY_ROUTER, tags=['Currency Data'], prefix='/api/v1/static')
app.include_router(COMPANY_INDUSTRY_ROUTER, tags=['Company Industry Data'], prefix='/api/v1/static')
# app.include_router(PROJECT_AREA_ROUTER, tags=['Project Area Data'], prefix='/api/v1/static')
app.include_router(ROLES_ROUTER, tags=['Roles'], prefix='/api/v1/static')
app.include_router(SERVICES_ROUTER, tags=['Services'], prefix='/api/v1/static')
# app.include_router(DISPUTE_TYPE_ROUTER, tags=['Dispute Type'], prefix='/api/v1/static')
# app.include_router(RATINGS_TAGS_ROUTER, tags=['Rating Tags'], prefix='/api/v1/static')
# app.include_router(ADMIN_ROUTER, tags=['Admin'], prefix='/api/v1')
app.include_router(NOTIFICATIONS_ROUTER, tags=['Notification APIs'], prefix='/api/v1')
app.include_router(PERMISSIONS_ROUTER, tags=['Permissions APIs'], prefix='/api/v1')
app.include_router(FEATURES, tags=['Features'], prefix='/api/v1')
app.include_router(CLIENT_ONBOARDING_ROUTER_V2, tags=['Client Onboarding APIs V2'], prefix='/api/v2')
app.include_router(REQUESTS_ROUTER_V2, tags=['Requests APIs V2'], prefix='/api/v2')
app.include_router(LEGAL_ROUTER, tags=['Legal flow APIs'], prefix='/api/v1')
app.include_router(TALENT_ROUTER, tags=['Talent APIs'], prefix='/api/v1')
# Organization Admin APIs
app.include_router(ORGANIZATION_ROUTER, tags=['[Org Admin] Organisation APIs'], prefix='/api/v1')
app.include_router(ORGANISATION_INVITATION_ROUTER, tags=['[Org Admin] Organisation Invitation API'], prefix='/api/v1')
app.include_router(ORGANISATION_USER_ROUTER, tags=['[Org Admin] Organisation User API'], prefix='/api/v1')
app.include_router(DEPARTMENTS_ROUTER, tags=['[Org Admin] Departments APIs'], prefix='/api/v1')
app.include_router(COHORT_ROUTER, tags=['[Org Admin] Cohort APIs'], prefix='/api/v1')
app.include_router(COHORT_USERS_ROUTER, tags=['[Org Admin] Cohort Users APIs'], prefix='/api/v1')

app.include_router(TALENT_ROUTER, tags=['[Org Admin] Talent APIs'], prefix='/api/v1')

# add exception handlers
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)

# add middlewares
app.add_middleware(ExceptionHandlerMiddleware)
app.add_middleware(RequestsTrackerMiddleware)
app.add_middleware(GZipMiddleware, minimum_size=1000)

if config.ALLOWED_ORIGINS:
    allowed_origins = [origin.strip() for origin in config.ALLOWED_ORIGINS.split(',') if origin.strip()]
else:
    allowed_origins = ['*']

app.add_middleware(CORSMiddleware, allow_origins=allowed_origins, allow_credentials=True, allow_methods=['*'], allow_headers=['*'])


@app.get('/docs', include_in_schema=False)
async def get_documentation(request: Request, _username: str = Depends(authorize_docs)):
    return get_swagger_ui_html(
        openapi_url=f"{request.scope.get('root_path')}{app.openapi_url}", oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url, title=app.title, swagger_ui_parameters=app.swagger_ui_parameters
    )


@app.get('/redoc', include_in_schema=False)
async def get_redoc_documentation(request: Request, _username: str = Depends(authorize_docs)):
    return get_redoc_html(openapi_url=f"{request.scope.get('root_path')}{app.openapi_url}", title=app.title)


@app.get(app.swagger_ui_oauth2_redirect_url, include_in_schema=False)
async def swagger_ui_redirect():
    return get_swagger_ui_oauth2_redirect_html()


@app.get('/openapi.json', include_in_schema=False)
async def openapi(_username: str = Depends(authorize_docs)):
    return get_openapi(title=app.title, version=app.version, tags=app.openapi_tags, routes=app.routes)


@app.on_event('startup')
async def startup_event():
    logger.debug(f'App startup: {str(date_utils.get_current_date_time())}')
    await mongo_utils.create_indexes()


@app.on_event('shutdown')
def shutdown_event():
    logger.debug(f'App shutdown: {str(date_utils.get_current_date_time())}')


@app.get('/health-check', tags=['Health-Check'], include_in_schema=False)
async def health_check():
    return {'message': app.title}


# @app.get('/', tags=['Root'], include_in_schema=False)
# async def read_root():
#    return {'message': app.title}
