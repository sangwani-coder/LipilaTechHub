# LipilaHub

Welcome to **LipilaHub**, the central administrative platform for **Lipila Technologies Ltd**. This system serves as the backbone for managing staff, overseeing operations, and coordinating administrative tasks related to our other projects, including **Luso** and **SmartSkool**.

---

## Features

- **Staff Management**: Add, edit, and manage employee records and roles.
- **Operations Dashboard**: Monitor and streamline administrative workflows.
- **Site Coordination**: Oversee and integrate tasks related to Luso and SmartSkool.
- **Access Control**: Role-based permissions for secure and efficient operations.

---

## Technology Stack

- **Backend**: [Django](https://www.djangoproject.com/)
- **Frontend**: [HTML5](https://developer.mozilla.org/en-US/docs/Web/HTML), [CSS3](https://developer.mozilla.org/en-US/docs/Web/CSS), [JavaScript](https://developer.mozilla.org/en-US/docs/Web/JavaScript)
- **Database**: [PostgreSQL](https://www.postgresql.org/)
- **Hosting**: [Nginx](https://nginx.org/), [Gunicorn](https://gunicorn.org/)

---

## Installation

### Prerequisites

Ensure you have the following installed on your system:
- Python 3.8+
- PostgreSQL
- Git

### Steps

1. Clone the repository:
   
   git clone https://github.com/Lipila-tech/lipilahub.git
   cd lipilahub

2. Set up a virtual environment and activate it:
    
    python3 -m venv venv
    source venv/bin/activate

3. Install dependencies:

    pip install -r requirements.txt

4. Set up the database:

    python manage.py makemigrations
    python manage.py migrate

5. Create a superuser:

    python manage.py createsuperuser
    
6. Run the development server:
    
    python manage.py runserver


    Access the platform at http://localhost:8000.

## Usage
Log in as an administrator using your superuser credentials. Navigate through the intuitive dashboard to manage staff, monitor tasks, and oversee other projects. Use role-based access controls to delegate responsibilities securely.

## Contribution


## License

This project is licensed under the MIT License. See the LICENSE file for details.
Contact

For any inquiries or support, contact Lipila Technologies Ltd at:

    Email: 
    Website: 


### Credits

    HTMLUP (html5up.net | @ajlkn)