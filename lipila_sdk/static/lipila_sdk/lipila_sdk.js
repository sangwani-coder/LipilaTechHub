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
                    padding: 12px;
                    font-size: 16px;
                    border-radius: 4px;
                    cursor: pointer;
                    transition: background-color 0.3s;
                }

                #lipila-form button:hover {
                    background-color: #0056b3;
                }

                /* Responsive styling */
                @media (max-width: 768px) {
                    #lipila-form-container {
                        padding: 15px;
                        max-width: 90%;
                    }

                    #lipila-form-container h3 {
                        font-size: 1.3em;
                    }

                    #lipila-form input, #lipila-form select {
                        font-size: 13px;
                        padding: 8px;
                    }

                    #lipila-form button {
                        padding: 10px;
                        font-size: 14px;
                    }
                }

                @media (max-width: 480px) {
                    #lipila-form-container {
                        padding: 10px;
                    }

                    #lipila-form-container h3 {
                        font-size: 1.1em;
                    }

                    #lipila-form input, #lipila-form select {
                        font-size: 12px;
                        padding: 6px;
                    }

                    #lipila-form button {
                        padding: 8px;
                        font-size: 13px;
                    }
                }
            </style>

            <div id="lipila-form-container">
                <img src="http://localhost:8000/static/images/favicon.ico" alt="Lipila Logo">
                <h3>Checkout with Lipila</h3>
                <form id="lipila-form">
                    <label for="mobile_number">Mobile Number:</label>
                    <input type="text" id="mobile_number" name="mobile_number" required placeholder="0967223344" pattern="^0(7|9)\\d{8}$">

                    <label for="provider">Provider:</label>
                    <select id="provider" name="provider" required>
                        <option value="mtn">MTN</option>
                        <option value="airtel">Airtel</option>
                    </select>

                    <label for="amount">Amount:</label>
                    <input type="number" id="amount" name="amount" required placeholder="Enter amount">

                    <label for="description">Description:</label>
                    <input type="text" id="description" name="description" required placeholder="Payment description">

                    <label for="store">Store Code:</label>
                    <input type="text" id="store" name="store" required placeholder="Enter store code">

                    <button type="submit">Submit</button>
                </form>
            </div>
        `;

        document.getElementById('lipila-form').addEventListener('submit', this.handleSubmit.bind(this));
    }

    async handleSubmit(event) {
        event.preventDefault();
        const form = event.target;
        const formData = new FormData(form);

        try {
            const response = await fetch(this.apiUrl, {
                method: 'POST',
                body: formData,
            });

            const result = await response.json();
            if (result.status === 'success') {
                alert('Payment submitted successfully');
            } else {
                alert(`Error: ${result.message}`);
            }
        } catch (error) {
            console.error('Error submitting payment:', error);
            alert('Error submitting payment');
        }
    }
}

// Attach the LipilaSDK class to the window object
window.LipilaSDK = LipilaSDK;
