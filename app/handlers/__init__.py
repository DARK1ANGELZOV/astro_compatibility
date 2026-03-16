from .user_profile_create import router as user_profile_create_router
from .partner_profile_create import router as person_profile_create_router

all_routers = [user_profile_create_router, person_profile_create_router]
