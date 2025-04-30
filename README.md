# LBS

Lipila Business Suite is a suite of Powerfull, easy-to-use tools that drive business success. utilizing the latest technology to Create and Manage Quotes, Invoices, Inventory, Collect Mobile Payments and Generate Reports. 

## Features

- Create and manage professional quotes and invoices effortlessly.
- Track and manage inventory with real-time updates.
- Accept mobile payments securely and efficiently.
- Generate detailed reports to analyze business performance.
- User-friendly dashboard for seamless navigation.
- Role-based access control for enhanced security.
- Multi-language and multi-currency support.
- Integration with popular payment gateways.
- Automated reminders for overdue payments.
- Export data in various formats for external use.
- Mobile-friendly design for on-the-go access.
- Regular updates with new features and improvements.


## Technology Stack

- **Backend**: [Django](https://www.djangoproject.com/)
- **Frontend**: [HTML5](https://developer.mozilla.org/en-US/docs/Web/HTML), [CSS3](https://developer.mozilla.org/en-US/docs/Web/CSS), [JavaScript](https://developer.mozilla.org/en-US/docs/Web/JavaScript)
- **Database**: [PostgreSQL](https://www.postgresql.org/)
- **Caching**: [Redis](https://redis.io/)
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
   
   git clone https://github.com/Lipila-tech/LipilaHub.git
   cd lipilahub

2. Set up a virtual environment and activate it:
    
    python3 -m venv venv
    source venv/bin/activate

3. Install dependencies:

    pip install -r requirements.txt

4. Install and setup Redis service

    Install Redis by following these steps:

    1. Update your package list and install Redis:
        ```bash
        sudo apt update
        sudo apt install redis
        ```

    2. Verify that Redis is running:
        ```bash
        sudo systemctl status redis
        ```

    3. Enable Redis to start on boot:
        ```bash
        sudo systemctl enable redis
        ```

    4. Test Redis installation:
        ```bash
        redis-cli ping
        ```
        You should see the response `PONG`.

4. Set up the database:

    python manage.py makemigrations
    python manage.py migrate

5. Create a superuser:

    python manage.py createsuperuser
    
6. Run the development server:
    
    python manage.py runserver


    Access the platform at http://localhost:8000.

## Contribution

### Contribution Guidelines

We welcome contributions to Lipila Business Suite! To contribute, please follow these steps:

#### For External Contributors

1. **Fork the repository**: Click the "Fork" button at the top right of the repository page to create your own copy.

2. **Clone your fork**: Clone your forked repository to your local machine.
    ```bash
    git clone https://github.com/your-username/LipilaHub.git
    cd LipilaHub
    ```

3. **Create a branch**: Create a new branch for your feature or bug fix.
    ```bash
    git checkout -b feature-or-bugfix-name
    ```

4. **Make your changes**: Implement your feature or fix the bug.

5. **Test your changes**: Ensure your changes do not break existing functionality.

6. **Commit your changes**: Write a clear and concise commit message.
    ```bash
    git add .
    git commit -m "Description of your changes"
    ```

7. **Push your changes**: Push your branch to your forked repository.
    ```bash
    git push origin feature-or-bugfix-name
    ```

8. **Create a pull request**: Go to the original repository and open a pull request from your branch.

#### For Employees/Team Members

1. **Clone the repository**: Clone the main repository directly to your local machine.
    ```bash
    git clone https://github.com/Lipila-tech/LipilaHub.git
    cd LipilaHub
    ```

2. **Create a branch**: Create a new branch for your feature or bug fix.
    ```bash
    git checkout -b feature-or-bugfix-name
    ```

3. **Make your changes**: Implement your feature or fix the bug.

4. **Test your changes**: Ensure your changes do not break existing functionality.

5. **Commit your changes**: Write a clear and concise commit message.
    ```bash
    git add .
    git commit -m "Description of your changes"
    ```

6. **Push your changes**: Push your branch to the main repository.
    ```bash
    git push origin feature-or-bugfix-name
    ```

7. **Create a pull request**: Open a pull request from your branch for review.

### Code of Conduct

Please adhere to our [Code of Conduct](CODE_OF_CONDUCT.md) when contributing to this project.

Thank you for your contributions!

## License

This project is licensed under the MIT License. See the LICENSE file for details.
Contact

For any inquiries or support, contact Lipila Technologies Ltd at:

    Email: 
    Website: 

### Credits

    HTMLUP (html5up.net | @ajlkn)