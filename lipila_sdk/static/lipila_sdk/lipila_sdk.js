class LipilaSDK {
    constructor(apiUrl) {
        this.apiUrl = apiUrl;
    }

    renderForm(containerId) {
        const container = document.getElementById(containerId);
        if (!container) {
            console.error(`Container with id ${containerId} not found`);
            return;
        }

        container.innerHTML = `
            <style>
                /* Base styling */
                #lipila-form-container {
                    font-family: Arial, sans-serif;
                    border: 1px solid #ddd;
                    border-radius: 8px;
                    padding: 20px;
                    max-width: 400px;
                    margin: 20px auto;
                    background-color: #f9f9f9;
                    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
                }
                
                #provider-logo {
                        width: 30px;
                        height: auto;
                    }

                #provider-text {
                        font-size: 14px;
                        color: #333;
                }

                #lipila-form-container img {
                    display: block;
                    margin: 0 auto 15px auto;
                    width: 60px;
                }

                #lipila-form-container h3 {
                    text-align: center;
                    color: #333;
                    margin-bottom: 20px;
                    font-size: 1.5em;
                }

                #lipila-form label {
                    display: block;
                    margin: 10px 0 5px;
                    color: #555;
                    font-size: 14px;
                }

                #lipila-form input, #lipila-form select {
                    width: calc(100% - 10px);
                    padding: 10px;
                    margin-bottom: 15px;
                    border: 1px solid #ccc;
                    border-radius: 4px;
                    font-size: 14px;
                }

                #lipila-form button {
                    width: 100%;
                    background-color: #007BFF;
                    color: white;
                    border: none;
                    padding: 10px;
                    border-radius: 4px;
                    cursor: pointer;
                }

                #lipila-form button:hover {
                    background-color: #0056b3;
                }

                .loader {
                    border: 4px solid #f3f3f3;
                    border-radius: 50%;
                    border-top: 4px solid #3498db;
                    width: 20px;
                    height: 20px;
                    -webkit-animation: spin 2s linear infinite;
                    animation: spin 2s linear infinite;
                }

                @-webkit-keyframes spin {
                    0% { -webkit-transform: rotate(0deg); }
                    100% { -webkit-transform: rotate(360deg); }
                }

                @keyframes spin {
                    0% { transform: rotate(0deg); }
                    100% { transform: rotate(360deg); }
                }
            </style>

            <div id="lipila-form-container">
                <img src="https://via.placeholder.com/120x50.png?text=Lipila+Logo" alt="Lipila Logo">
                <h3 id="title">Checkout with Lipila</h3>
                <form id="lipila-form">
                    <label for="mobile_number">Mobile Number:</label>
                    <input type="text" id="mobile_number" name="mobile_number" required placeholder="0967223344"
                    pattern="^0(7|9)\\d{8}$">
                    <span id="provider-text" style="display: none;"></span>
                    <img id="provider-logo" src="" alt="Momo Wallet Provider logo" style="display:none;">
                    <label for="amount">Amount:</label>
                    <input type="number" id="amount" name="amount" required placeholder="Enter amount">

                    <label for="description">Description:</label>
                    <input type="text" id="description" name="description" required placeholder="Payment description">

                    <input type="hidden" id="appId" name="appId" required readonly>
                    <input type="hidden" id="apiKey" name="apiKey" required readonly>
                    <input type="hidden" id="hidden-provider" name="provider" value="none" required>
                    
                    <button type="submit">
                        Submit
                        <span class="loader" style="display: none;"></span>
                    </button>
                </form>
            <a href="#" target=_blank>Lipila Terms of Service</a>
            </div>
        `;

        document.getElementById('lipila-form').addEventListener('submit', this.handleSubmit.bind(this));
        document.getElementById('mobile_number').addEventListener('input', this.updateProvider.bind(this));
    }

    updateProvider() {
        const mobileNumber = document.getElementById('mobile_number').value;
        const providerLogo = document.getElementById('provider-logo');
        const providerText = document.getElementById('provider-text');
        const hiddenProvider = document.getElementById('hidden-provider');


        if (mobileNumber.startsWith('096') || mobileNumber.startsWith('076')) {
            providerLogo.src = '/static/lipila/images/logos/mtn.png';
            providerLogo.alt = 'logo';
            providerLogo.style.display = 'block';
            providerText.style.display = 'block';
            providerText.innerHTML = "MTN Momo"
            hiddenProvider.value = 'mtn';
        } else if (mobileNumber.startsWith('097') || mobileNumber.startsWith('077')) {
            providerLogo.src = '../images/logos/airtel.png';
            providerLogo.alt = 'logo';
            providerLogo.style.display = 'block';
            providerText.style.display = 'block';
            providerText.innerHTML = "Airtel Money"
            hiddenProvider.value = 'airtel';
        } else {
            providerLogo.style.display = 'none';
            providerText.style.display = 'none';
            hiddenProvider.value = 'none';
            providerText.style.display = 'none';
        }
    }

    async handleSubmit(event) {
        event.preventDefault();
        const form = event.target;
        const formData = new FormData(form);
        const submitButton = form.querySelector('button');
        const loader = submitButton.querySelector('.loader');

        loader.style.display = 'inline-block';
        submitButton.disabled = true;
        // submitButton.innerHTML = 'Processing...';

        try {
            const response = await fetch(this.apiUrl, {
                method: 'POST',
                body: formData,
            });

            const result = await response.json();
            if (result.success) {
                alert('Payment submitted successfully');
            } else {
                alert(`Error: ${result.message}`);
            }
        } catch (error) {
            alert('Error submitting payment');
        } finally {
            loader.style.display = 'none';
            submitButton.disabled = false;
            // submitButton.innerHTML = 'Submit';
        }
    }
}

// Attach the LipilaSDK class to the window object
window.LipilaSDK = LipilaSDK;