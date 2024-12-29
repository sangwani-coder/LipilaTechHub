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
            <form id="lipila-form">
                <label for="mobile_number">Mobile Number:</label>
                <input type="text" id="mobile_number" name="mobile_number" required placeholder="0967223344" pattern="^0(7|9)\\d{8}$">
                <label for="provider">Provider:</label>
                <select id="provider" name="provider" required>
                    <option value="mtn">MTN</option>
                    <option value="airtel">Airtel</option>
                </select>
                <label for="amount">Amount:</label>
                <input type="number" id="amount" name="amount" required>
                <label for="description">Description:</label>
                <input type="text" id="description" name="description" required>
                <label for="store">Store Code:</label>
                <input type="text" id="store" name="store" required>
                <button type="submit">Submit</button>
            </form>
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