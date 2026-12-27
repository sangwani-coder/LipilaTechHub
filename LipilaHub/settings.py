import environ
import os
from pathlib import Path
from datetime import timedelta
# import redis


BASE_DIR = Path(__file__).resolve().parent.parent

# Initialize environ
env = environ.Env(
    # set casting, default value
    DEBUG=(bool, False)
)

# Read the .env file
environ.Env.read_env(BASE_DIR / '.env')

# ==============SET ENV VARS ==================

# Security settings
SECRET_KEY = env('SECRET_KEY')
DEBUG = env.bool('DEBUG')
GEMINI_API_KEY = env('GEMINI_API_KEY', default=None)

# Twillio API
SMS_BACKEND = 'sms.backends.twilio.SmsBackend'
TWILIO_ACCOUNT_SID = env('TWILIO_ACCOUNT_SID', default=None)
TWILIO_AUTH_TOKEN = env('TWILIO_AUTH_TOKEN', default=None)

# Email Configuration
EMAIL_BACKEND =  env('EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend')
EMAIL_HOST =  env('EMAIL_HOST', default=None)
EMAIL_PORT =  env('EMAIL_PORT', default=None)
EMAIL_USE_TLS =  env('EMAIL_USE_TLS', default='587')
EMAIL_HOST_USER =  env('EMAIL_ID', default=None)
EMAIL_HOST_PASSWORD =  env('EMAIL_PW', default=None)
DEFAULT_FROM_EMAIL =  env('DEFAULT_FROM_EMAIL', default=None)

ADMIN_USER_NAME= env("ADMIN_USER_NAME", default="Adminuser")
ADMIN_USER_EMAIL= env("ADMIN_USER_EMAIL", default=None)
ADMIN_USER_PASSWORD= env("ADMIN_USER_PASSWORD", default=None)

ALLOWED_HOSTS = env.list(
    "ALLOWED_HOSTS", default=["localhost", '127.0.0.1'])


CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173", # Vite default port
    "http://localhost:3000", # Vite default port
    "https://lipila-tech.github.io",
]


INSTALLED_APPS = [
    'commanddesk',
    'rest_framework',
    'rest_framework.authtoken',
    'corsheaders',
        
    'django.contrib.sites',
    'django.contrib.flatpages',
    'django.contrib.admindocs',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

SITE_ID = 1

MIDDLEWARE = [
    'django.contrib.flatpages.middleware.FlatpageFallbackMiddleware',
    'django.contrib.admindocs.middleware.XViewMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'corsheaders.middleware.CorsMiddleware',
]

# 1. Add to REST_FRAMEWORK config
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_THROTTLE_RATES': {
        'anon': '3/day',  # Limit anonymous users to 5 applications per day
    }
}

# 2. JWT Settings
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=1),
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# Admins and Managers
# https://docs.djangoproject.com/en/5.1/ref/settings/#admins
MANAGERS=[]
ADMINS=[]

if all([ADMIN_USER_NAME, ADMIN_USER_EMAIL]):
    ADMINS +=[

        (f'{ADMIN_USER_NAME}', f'{ADMIN_USER_EMAIL}')

    ]
    MANAGERS=ADMINS

ROOT_URLCONF = 'LipilaHub.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'LipilaHub.wsgi.application'

# AUTH_USER_MODEL = 'accounts.User'
# Database configuration
# https://docs.djangoproject.com/en/5.1/ref/settings/#databases

if not DEBUG:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": env('DB_NAME'),
            "USER": env('DB_USER'),
            "PASSWORD": env('DB_PASSWORD'),
            "HOST": env('DB_HOST'),
            "PORT": env('DB_PORT', default=3306),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }


# # Redis Configuration
# # https://docs.djangoproject.com/en/5.1/topics/cache/#redis
# REDIS_HOST = env('REDIS_HOST', 'localhost')
# REDIS_PORT = env('REDIS_PORT', '6379')
# REDIS_DB = env('REDIS_DB', '0')
# REDIS_PASSWORD = env('REDIS_PASSWORD', default=None)

# REDIS_CLIENT = redis.Redis(
#     host=REDIS_HOST,
#     port=REDIS_PORT,
#     db=REDIS_DB,
#     password=REDIS_PASSWORD,
#     decode_responses=True
# )

# # Cache configuration
# # https://docs.djangoproject.com/en/5.1/topics/cache/
# CACHES = {
#     "default": {
#         "BACKEND": "django.core.cache.backends.redis.RedisCache",
#         "LOCATION": f"redis://:{REDIS_PASSWORD}@127.0.0.1:{REDIS_PORT}/",
#         "OPTIONS": {
#             "CLIENT_CLASS": "django_redis.client.DefaultClient",
#         }
#     }
# }

# Password validation
# https://docs.djangoproject.com/en/5.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.1/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Africa/Lusaka'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.1/howto/static-files/

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
MEDIA_URL = '/media/'

# Default primary key field type
# https://docs.djangoproject.com/en/5.1/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

SECURE_CONTENT_TYPE_NOSNIFF = True
CORS_ORIGIN_ALLOW_ALL = True

LOGIN_URL = 'accounts:login'

LOGOUT_URL="login"

SITE_NAME = "L-Tech Corporate API"

# Celery Configuration
# CELERY_BROKER_URL = f"redis://:{REDIS_PASSWORD}@127.0.0.1:{REDIS_PORT}/0"
# CELERY_RESULT_BACKEND = f"redis://:{REDIS_PASSWORD}@127.0.0.1:{REDIS_PORT}/0"
# CELERY_ACCEPT_CONTENT = ['json']
# CELERY_TASK_SERIALIZER = 'json'
# CELERY_RESULT_SERIALIZER = 'json'
# CELERY_TIMEZONE = 'Africa/Lusaka'
