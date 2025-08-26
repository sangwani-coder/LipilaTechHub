import os
from pathlib import Path
import redis
import environ

env = environ.Env()
environ.Env.read_env()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = env('SECRET_KEY')
DEBUG = True
BASE_URL = env('BASE_URL')
ALLOWED_HOSTS = ["localhost", ".lipila.tech", "54.175.44.65", '192.168.0.116', '127.0.0.1']

CSRF_TRUSTED_ORIGINS = [
    'https://lbs.lipila.tech',  "http://localhost", "http://lbs.lipila.tech"]


# 3rd party API Configurations

# Airtel API
AIRTEL_CLIENT_ID = env("AIRTEL_CLIENT_ID")
AIRTEL_CLIENT_SECRET_KEY = env("AIRTEL_CLIENT_SECRET_KEY")
CALLBACK_URL_AIRTEL = env("CALLBACK_URL_AIRTEL")

# MTN API
MTN_TARGET_ENV = env("MTN_TARGET_ENV")
MTN_COLLECTIONS_KEY = env("MTN_COLLECTIONS_KEY")
MTN_DISBURSEMENT_KEY = env("MTN_DISBURSEMENT_KEY")
MTN_BASE_URL = env("MTN_BASE_URL")
MTN_API_USER = env("MTN_API_USER_DEV")
MTN_API_KEY = env("MTN_API_KEY_DEV")

# Lipila API
LIPILA_MTN_ENDPOINT = env('LIPILA_MTN_ENDPOINT')
LIPILA_AIRTEL_ENDPOINT = env('LIPILA_AIRTEL_ENDPOINT')

CALLBACK_HOST = env("CALLBACK_HOST")
LIPILA_STATUS_CALLBACK = env("LIPILA_STATUS_CALLBACK")


SMS_BACKEND = 'sms.backends.twilio.SmsBackend'
TWILIO_ACCOUNT_SID = env('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = env('TWILIO_AUTH_TOKEN')

INSTALLED_APPS = [
    'widget_tweaks',
    'accounts_manager',
    'school_manager',
    'patron',
    'kwacha',
    'hr_hub',
    'sales',
    'investment',
    'commanddesk',
    'api',
    'lipila',
    'rest_framework',
    'rest_framework.authtoken',
    'corsheaders',
    'crispy_forms',
    'crispy_bootstrap5',
    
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
    # 'csp.middleware.CSPMiddleware',
    'corsheaders.middleware.CorsMiddleware',
]

CRISPY_TEMPLATE_PACK = 'bootstrap5'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework.authentication.TokenAuthentication',
    ),
    # 'DEFAULT_PERMISSION_CLASSES': (
    #     'rest_framework.permissions.IsAdminUser',
    # ),
}

SITE_ID = 1

# Email Configuration
EMAIL_BACKEND = env('EMAIL_BACKEND')
EMAIL_HOST = env('EMAIL_HOST')
EMAIL_PORT = env('EMAIL_PORT')
EMAIL_USE_TLS = env('EMAIL_USE_TLS')
EMAIL_HOST_USER = env('EMAIL_ID')
EMAIL_HOST_PASSWORD = env('EMAIL_PW')

DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL')

ADMIN_USER_NAME=env("ADMIN_USER_NAME", default="Adminuser")
ADMIN_USER_EMAIL=env("ADMIN_USER_EMAIL", default=None)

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
                'commanddesk.context_processors.features_list'
            ],
        },
    },
]

WSGI_APPLICATION = 'LipilaHub.wsgi.application'

AUTH_USER_MODEL = 'accounts_manager.User'
# Database configuration
# https://docs.djangoproject.com/en/5.1/ref/settings/#databases

if env('DB') == "sqlite3":
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
elif env('DB') == 'postgres':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql_psycopg2',
            'NAME': env("DB_NAME"),
            'USER': env("DB_USER"),
            'PASSWORD': env("DB_PASSWORD"),
            'HOST': env("DB_HOST"),
            'PORT': env("DB_PORT"),
            'DISABLE_SERVER_SIDE_CURSORS': True,
        }
    }


# Redis Configuration
# https://docs.djangoproject.com/en/5.1/topics/cache/#redis
REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = os.getenv('REDIS_PORT', '6379')
REDIS_DB = os.getenv('REDIS_DB', '0')
REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', '')

REDIS_CLIENT = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=REDIS_DB,
    password=REDIS_PASSWORD,
    decode_responses=True
)

# Cache configuration
# https://docs.djangoproject.com/en/5.1/topics/cache/
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": f"redis://:{REDIS_PASSWORD}@127.0.0.1:{REDIS_PORT}/",
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        }
    }
}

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
STATICFILES_DIRS = [
    os.path.join(BASE_DIR, 'static'),
    os.path.join(BASE_DIR, 'investment/static/')
    ]
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
MEDIA_URL = '/media/'

# Default primary key field type
# https://docs.djangoproject.com/en/5.1/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

SECURE_CONTENT_TYPE_NOSNIFF = True
CORS_ORIGIN_ALLOW_ALL = True

LOGIN_URL = 'accounts:login'

LOGOUT_URL="login"

SITE_NAME = "Lipila Business Suite"

# Celery Configuration
CELERY_BROKER_URL = f"redis://:{REDIS_PASSWORD}@127.0.0.1:{REDIS_PORT}/0"
CELERY_RESULT_BACKEND = f"redis://:{REDIS_PASSWORD}@127.0.0.1:{REDIS_PORT}/0"
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'Africa/Lusaka'