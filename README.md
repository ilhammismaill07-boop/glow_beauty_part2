# Glow Beauty

## Description

Glow Beauty is an online beauty store application developed
using Django. Vendors can create stores and manage their
products, while buyers can browse products, make purchases
and leave reviews.

The application also provides a REST API that allows users
to retrieve store and product information. Vendors can create
stores, add products and retrieve reviews through the API.

## Features

- Vendor and buyer registration and login.
- Store and product management for vendors.
- Shopping cart using Django sessions.
- Stock validation during checkout.
- Checkout and purchase invoices.
- Verified and unverified product reviews.
- One review per buyer per product per day.
- Password recovery with expiring, single-use reset tokens.
- User permissions and form validation.
- Automatic creation of vendor and buyer groups.
- REST API with JSON and XML response formats.
- API authentication and permission checks.
- Glam Corner page for displaying Reddit posts.

## Technologies Used

- Python
- Django
- HTML
- CSS
- MariaDB
- MySQLclient
- Django REST Framework
- Django REST Framework XML
- Python Requests
- Postman

## Database Setup

MariaDB 11.4 is used as the relational database backend.

1. Download and install MariaDB from:
   https://mariadb.org/download/?t=mariadb&p=mariadb&r=11.4.14&os=windows&cpu=x86_64&pkg=msi&mirror=liquidtelecom

2. Open the MariaDB client and log in as the root user.

3. Create the database:

   ```sql
   CREATE DATABASE glow_beauty_part2_db CHARACTER SET utf8mb4;
   ```

4. Create a database user:

   ```sql
   CREATE USER 'glow_beauty'@'localhost'
   IDENTIFIED BY 'YourPassword';
   ```

   If the user already exists, use the existing database
   user's password instead.

5. Grant the user access to the application database:

   ```sql
   GRANT ALL PRIVILEGES ON glow_beauty_part2_db.*
   TO 'glow_beauty'@'localhost';
   ```

6. Grant access to the separate database used for testing:

   ```sql
   GRANT ALL PRIVILEGES ON test_glow_beauty_part2_db.*
   TO 'glow_beauty'@'localhost';
   ```

7. Exit the MariaDB client:

   ```sql
   EXIT;
   ```

## Installation

1. Clone the GitHub repository:

   ```powershell
   git clone https://github.com/ilhammismaill07-boop/glow_beauty_part2.git 
   ```

2. Open the downloaded project folder containing manage.py:

   ```powershell
   cd glow_beauty_part2
   ```

3. Create a virtual environment:

   ```powershell
   python -m venv myenv
   ```

4. Activate the virtual environment:

   ```powershell
   .\myenv\Scripts\Activate.ps1
   ```

5. Install the required packages:

   ```powershell
   python -m pip install -r requirements.txt
   ```

6. Set the database password:

   ```powershell
   $env:DB_PASSWORD = "YourPasswordHere"
   ```

   Use the password created for the MariaDB database user.

7. Generate and set the Django secret key:

   ```powershell
   $env:DJANGO_SECRET_KEY = python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```

   The database password and secret key environment variables
   must be set again when opening a new terminal. The same
   secret key should be reused to preserve existing sessions.

8. Apply the database migrations:

   ```powershell
   python manage.py migrate
   ```

   The Vendors and Buyers groups and their permissions
   are automatically set up after migrations.

9. Create a superuser for administrative access (optional):

   ```powershell
   python manage.py createsuperuser
   ```

10. Run the development server:

    ```powershell
    python manage.py runserver
    ```

11. Open the website link in your browser

## How to Use

Register as a vendor to create stores and manage products.

Register as a buyer to browse products, add items to the
shopping cart, complete purchases and leave reviews.

Reviews are marked as verified if the buyer has previously
purchased the product. Otherwise, they are marked as unverified.

A buyer can only submit one review for the same product
per day through the website.

Stock is checked during checkout to prevent buyers from
purchasing quantities that are unavailable.

Database transactions are used during checkout to ensure
that stock updates and purchase records are saved together.

## Email Functionality

Purchase invoices and password reset emails are displayed
in the terminal using Django's console email backend.

Password reset links expire after ten minutes and can
only be used once.

If an invoice email fails to send, the purchase records
remain stored in the database. A warning message is
displayed and the buyer can still view the invoice
after checkout.

The console email backend is used for development and
testing rather than sending emails to an actual inbox.

## REST API

Django REST Framework is used to provide API endpoints
for stores, products and reviews.

Serializers convert model data into a suitable format
for API responses and validate incoming data.

The API supports JSON and XML response formats.

### API Endpoints

| Method | Endpoint | Access |
| --- | --- | --- |
| GET | /api/vendors/{vendor_id}/stores/ | Vendors and buyers |
| GET | /api/stores/{store_id}/products/ | Vendors and buyers |
| POST | /api/stores/ | Vendors |
| POST | /api/stores/{store_id}/products/ | Store owner |
| GET | /api/products/{product_id}/reviews/ | Product owner |

Replace the IDs in the endpoints with the relevant
vendor, store or product ID.

### API Authentication

Basic Authentication is used to authenticate API users.

To test the API using Postman:

1. Select the required HTTP method and enter the API URL.
2. Open the Authorization tab.
3. Select Basic Auth.
4. Enter the username and password of a registered user.
5. For POST requests, select Body, raw and JSON.
6. Enter the required data and send the request.

To create a store, use the following JSON data:

```json
{
    "name": "Glow Cosmetics",
    "description": "A beauty and skincare store."
}
```

To add a product to a store, use the following JSON data:

```json
{
    "name": "Lip Gloss",
    "description": "A moisturising lip gloss.",
    "price": "89.99",
    "stock": 20
}
```

To retrieve an XML response, add the following header
to the GET request in Postman:

```text
Accept: application/xml
```

### HTTP Status Codes

- 200: Request completed successfully.
- 201: A new resource was created successfully.
- 400: Invalid data was submitted.
- 401: Authentication is required.
- 403: The user does not have permission.
- 404: The requested resource was not found.

## Reddit Integration

The Glam Corner page is designed to display posts from
the BeautyRecommendation subreddit.

The Python Requests module is used to send a GET request
to Reddit. The JSON response is processed to retrieve
the title, author and link to each original post.

The page can be accessed through the Glam Corner link
on the website or through:

http://127.0.0.1:8000/reddit/

During testing, Reddit returned a 403 Forbidden response,
which prevented live posts from being retrieved.

Error handling is included to display a message when
Reddit posts are unavailable instead of causing the
website to crash.

Automated tests using mock responses were used to check
the Reddit functionality. Live retrieval of Reddit posts
could not be confirmed due to the access restriction.

## Testing

Automated tests were created to check authentication,
permissions, shopping cart functionality, checkout,
reviews and password reset token validity.

Additional tests were created to check API authentication,
store and product retrieval, resource creation, vendor
ownership, invalid data and XML responses.

The Reddit integration was tested using mock responses
to check successful responses, empty responses and errors.

Additional tests also check group permissions, duplicate
reviews and checkout without an email address.

Vendor and buyer functionality was also tested manually.

Postman was used to test the REST API endpoints.
Screenshots of the API tests and automated test results
are included in the Testing folder.

To run the automated tests:

```powershell
python manage.py test shop
```

To check the Django configuration:

```powershell
python manage.py check --database default
```

Black and Flake8 were also used to check code formatting
and coding standards.

## Security

Database passwords and the Django secret key are stored
in environment variables rather than directly in the
source code.

Django authentication, permissions and form validation
are used to control access and protect user information.

Password reset tokens are hashed before being stored
in the database.

Vendors can only manage their own stores and products.

API authentication and permission checks prevent
unauthorised users from performing restricted operations.

Database transactions and row locking are used during
checkout to prevent stock-related issues.

Basic Authentication is used for local development.
HTTPS should be used if the application is deployed online.