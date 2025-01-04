# Lipila SDK Documentation

The Lipila SDK simplifies integrating mobile money payment forms into your web applications. It dynamically renders a payment form, validates mobile numbers, and submits payment requests to the specified API.

## Installation

Include the SDK in your project by adding the following script:


The Lipila SDK simplifies integrating mobile money payment forms into your web applications. It dynamically renders a payment form, validates mobile numbers, and submits payment requests to the specified API.
Installation

Include the SDK in your project by adding the following script:
    
    
        <script src="https://lipila.tech/static/lipila_sdk/lipila_sdk.js"></script>
    

## Setup

To initialize the SDK, set the apiUrl to your API endpoint:

    const sdk = new LipilaSDK("https://api-url/submit-payment");
    sdk.renderForm("form-container-id");


Replace "form-container-id" with the ID of the container where the form should be rendered.
Configuration

The following parameters must be dynamically injected into your HTML:

    api_key: Your application's API key.
    app_id: Your application's unique identifier.

## Example:

    <script>    
        const apiKey = "your-api-key";
        const appId = "your-app-id";
        document.getElementById("lipila-form").elements["appId"].value = appId;
    </script>

## Examples
### HTML Example

    <!DOCTYPE html>
    <html lang="en">
    <head>
        <title>Lipila Integration</title>
        <script src="path/to/lipila-sdk.js"></script>
    </head>
    <body>
        <div id="payment-form"></div>
        <script>
            const sdk = new LipilaSDK("https:/api-url/submit-payment");
            sdk.renderForm("payment-form");
        </script>
    </body>
    </html>

### React Example

    import React, { useEffect } from "react";

    const PaymentForm = () => {
        useEffect(() => {
            const sdk = new window.LipilaSDK("https://api-url/submit-payment");
            sdk.renderForm("react-payment-form");
        }, []);

        return <div id="react-payment-form"></div>;
    };

    export default PaymentForm;

### PHP Example

    <!DOCTYPE html>
    <html lang="en">
    <head>
        <title>Lipila Integration</title>
        <script src="path/to/lipila-sdk.js"></script>
    </head>
    <body>
        <div id="payment-form"></div>
        <script>
            const apiKey = "<?php echo getenv('API_KEY'); ?>";
            const appId = "<?php echo getenv('APP_ID'); ?>";

            const sdk = new LipilaSDK("https://api-url/submit-payment");
            sdk.renderForm("payment-form");

            document.getElementById("lipila-form").elements["appId"].value = appId;
        </script>
    </body>
    </html>

### Django Example

    <!DOCTYPE html>
    <html lang="en">
    <head>
        <title>Lipila Integration</title>
        <script src="{% static 'js/lipila-sdk.js' %}"></script>
    </head>
    <body>
        <div id="payment-form"></div>
        <script>
            const apiKey = "{{ api_key }}";
            const appId = "{{ app_id }}";

            const sdk = new LipilaSDK("{% url 'lipila:payment-api' %}");
            sdk.renderForm("payment-form");

            document.getElementById("lipila-form").elements["appId"].value = appId;
        </script>
    </body>
    </html>

## Features

    **Dynamic Form Rendering**: Automatically generates a payment form in the specified container.
    **Mobile Number Validation**: Validates mobile numbers for supported providers (MTN, Airtel).
    **API Integration**: Submits form data to Lipila API endpoint.

## Customization

You can override the default styling by targeting the #lipila-form-container element in your CSS.
Troubleshooting

## Form Not Rendering

1. Ensure the container ID passed to renderForm exists in the DOM.

## API Errors
1. Check the API response for error messages or validation issues.