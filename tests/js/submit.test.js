// Import the function
const { handleSubmit } = require('../../static/js/main');

describe('handleSubmit', () => {
	beforeEach(() => {
		// Mock `fetch` globally
		global.fetch = jest.fn();

		// Mock `window.location.href`
		delete window.location;
		window.location = { href: '' };
	});

	afterEach(() => {
		jest.resetAllMocks();
	});

	it('should display the loader, make a POST request, and redirect to success_url on success', async () => {
		// Mock the DOM elements
		document.body.innerHTML = `
			<form action="/test-endpoint">
				<button type="submit">
					<span class="loader" style="display: none;"></span>
				</button>
			</form>
		`;

		const form = document.querySelector('form');
		const submitButton = form.querySelector('button');
		const loader = submitButton.querySelector('.loader');

		// Mock `fetch` response
		fetch.mockResolvedValueOnce({
			ok: true,
			json: jest.fn().mockResolvedValueOnce({ success: true, success_url: '/success' }),
		});

		// Create a fake event object
		const event = {
			preventDefault: jest.fn(),
			target: form,
			submitter: submitButton,
		};

		// Call the function
		await handleSubmit(event);

		// Assertions
		expect(event.preventDefault).toHaveBeenCalled(); // Ensure default form submission is prevented
		expect(loader.style.display).toBe('inline-block'); // Ensure loader is visible
		expect(submitButton.disabled).toBe(true); // Ensure button is disabled

		expect(fetch).toHaveBeenCalledWith('/test-endpoint', expect.objectContaining({
			method: 'POST',
			body: expect.any(FormData),
			headers: { 'X-Requested-With': 'XMLHttpRequest' },
		})); // Ensure fetch is called with correct parameters

		expect(loader.style.display).toBe('none'); // Ensure loader is hidden after request
		expect(submitButton.disabled).toBe(false); // Ensure button is re-enabled
		expect(window.location.href).toBe('/success'); // Ensure redirection to success_url
	});

	it('should redirect to fail_url if the response contains success: false', async () => {
		// Mock the DOM elements
		document.body.innerHTML = `
			<form action="/test-endpoint">
				<button type="submit">
					<span class="loader" style="display: none;"></span>
				</button>
			</form>
		`;

		const form = document.querySelector('form');
		const submitButton = form.querySelector('button');
		const loader = submitButton.querySelector('.loader');

		// Mock `fetch` response
		fetch.mockResolvedValueOnce({
			ok: true,
			json: jest.fn().mockResolvedValueOnce({ success: false, fail_url: '/fail' }),
		});

		// Create a fake event object
		const event = {
			preventDefault: jest.fn(),
			target: form,
			submitter: submitButton,
		};

		// Call the function
		await handleSubmit(event);

		// Assertions
		expect(loader.style.display).toBe('none'); // Ensure loader is hidden after request
		expect(submitButton.disabled).toBe(false); // Ensure button is re-enabled
		expect(window.location.href).toBe('/fail'); // Ensure redirection to fail_url
	});

	it('should alert the user on fetch failure', async () => {
		// Mock the DOM elements
		document.body.innerHTML = `
			<form action="/test-endpoint">
				<button type="submit">
					<span class="loader" style="display: none;"></span>
				</button>
			</form>
		`;

		const form = document.querySelector('form');
		const submitButton = form.querySelector('button');
		const loader = submitButton.querySelector('.loader');

		// Mock `fetch` to throw an error
		fetch.mockRejectedValueOnce(new Error('Network error'));

		// Mock `alert`
		global.alert = jest.fn();

		// Create a fake event object
		const event = {
			preventDefault: jest.fn(),
			target: form,
			submitter: submitButton,
		};

		// Call the function
		await handleSubmit(event);

		// Assertions
		expect(loader.style.display).toBe('none'); // Ensure loader is hidden after error
		expect(submitButton.disabled).toBe(false); // Ensure button is re-enabled
		expect(global.alert).toHaveBeenCalledWith('An error occurred. Please try again later.');
	});
});
