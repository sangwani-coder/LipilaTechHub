import os
from pathlib import Path
from datetime import timedelta
# import redis


BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "django-insecure-b1sjuds^0ajc$u(90jvfa@y7$vag^5i6)*zxv6(b-uy6*^r*=^"
DEBUG = False
ALLOWED_HOSTS = ["localhost", 'pythonanywhere.com']


CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173", # Vite default port
    "http://localhost:3000", # Vite default port
    "https://lipila-tech.github.io",
]

SMS_BACKEND = 'sms.backends.twilio.SmsBackend'
TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')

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

# Email Configuration
EMAIL_BACKEND =  os.getenv('EMAIL_BACKEND')
EMAIL_HOST =  os.getenv('EMAIL_HOST')
EMAIL_PORT =  os.getenv('EMAIL_PORT')
EMAIL_USE_TLS =  os.getenv('EMAIL_USE_TLS')
EMAIL_HOST_USER =  os.getenv('EMAIL_ID')
EMAIL_HOST_PASSWORD =  os.getenv('EMAIL_PW')

DEFAULT_FROM_EMAIL =  os.getenv('DEFAULT_FROM_EMAIL')

ADMIN_USER_NAME= os.getenv("ADMIN_USER_NAME", default="Adminuser")
ADMIN_USER_EMAIL= os.getenv("ADMIN_USER_EMAIL", default=None)
ADMIN_USER_PASSWORD= os.getenv("ADMIN_USER_PASSWORD", default=None)

# Admins and Managers
# https://docs.djangoproject.com/en/5.1/ref/settings/#admins
MANAGERS=[]
ADMINS=[()]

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
        "NAME": os.getenv('DB_NAME'),
        "USER": os.getenv('DB_USER'),
        "PASSWORD": os.getenv('DB_PASSWORD'),
        "HOST": os.getenv('DB_HOST', 'lipilaapi.mysql.pythonanywhere-services.com'),
        "PORT": os.getenv('DB_USER', 3306),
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
# REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
# REDIS_PORT = os.getenv('REDIS_PORT', '6379')
# REDIS_DB = os.getenv('REDIS_DB', '0')
# REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', '')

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