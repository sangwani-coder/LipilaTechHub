document.addEventListener("DOMContentLoaded", function () {
    // Toggle mobile menu
    const menuToggle = document.getElementById("menu-toggle");
    const mobileMenu = document.getElementById("mobile-menu");
    menuToggle.addEventListener("click", () => {
      mobileMenu.classList.toggle("hidden");
    });
});
    

document.addEventListener('DOMContentLoaded', function () {
	document.querySelectorAll(".messages li").forEach(function (msg) {
		// Auto-hide after 5 seconds
		setTimeout(() => {
			msg.style.opacity = "0"; // fade out
			setTimeout(() => msg.remove(), 500); // remove after fade
		}, 5000);

		// Manual close
		msg.querySelector(".close-message").addEventListener("click", function () {
			msg.style.opacity = "0";
			setTimeout(() => msg.remove(), 500);
		});
	});

});

document.addEventListener('DOMContentLoaded', function () {
	const form = document.querySelector("form")
	if (form) {
		form.addEventListener("submit", function (e) {
			var btn = document.getElementById('submitBtn');
			var loader = btn.querySelector('.loader');
			var spinner = btn.querySelector('.spinner-border');

			// Hide "Next" text only, not the entire content
			btn.firstChild.textContent = "Processing... ";

			loader.style.display = 'inline-block';
			spinner.classList.remove('hidden');

			btn.classList.add('opacity-50', 'cursor-not-allowed');
			btn.disabled = true;
		});
	}
});

/**
 * Dynamically update the discount amount based on the bill amount, min purchase, and max purchase amount.
 */
// $(document).ready(function () {
// 	// Calculate discounted amount
// 	function calculateDiscount() {
// 		const amount = parseFloat($('#ussdbillAmount').val());
// 		const discountType = $('#ussddiscount_type').val();
// 		const discountValue = parseFloat($('#discount-value').text());

// 		let discountedAmount = amount;
// 		if (discountType === 'percentage') {
// 			discountedAmount = amount - (amount * (discountValue / 100));
// 		} else {
// 			discountedAmount = amount - discountValue;
// 		}

// 		$('#discount-amount').text('ZMW ' + discountedAmount.toFixed(2));
// 		$('#ussd-amount').text('ZMW ' + discountedAmount.toFixed(2));
// 	}

// 	// Generate a random reference number
// 	function generateReference() {
// 		const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
// 		let result = 'LIP';
// 		for (let i = 0; i < 5; i++) {
// 			result += chars.charAt(Math.floor(Math.random() * chars.length));
// 		}
// 		return result;
// 	}

// 	// Initialize payment
// 	$('#initiate-payment').click(function () {
// 		// Validate inputs
// 		const mobileNumber = $('#ussdmobile_number').val();
// 		const amount = $('#ussdbillAmount').val();

// 		if (!mobileNumber.match(/^0(9|7)\d{8}$/)) {
// 			alert('Please enter a valid mobile number starting with 09 or 07');
// 			return;
// 		}

// 		if (!amount || parseFloat(amount) <= 0) {
// 			alert('Please enter a valid amount');
// 			return;
// 		}

// 		// Generate transaction details
// 		const transactionId = 'TXN' + Date.now();
// 		const referenceNumber = generateReference();

// 		// Display transaction details
// 		$('#transaction-id-display').text(transactionId);
// 		$('#reference-number-display').text(referenceNumber);
// 		$('#ussd-reference').text(referenceNumber);

// 		// Set hidden fields
// 		$('#transaction_id').val(transactionId);
// 		$('#reference_number').val(referenceNumber);

// 		// Show transaction details and confirm button
// 		$('#transaction-details').show();
// 		$('#initiate-payment').hide();
// 		$('#confirm-payment').show();

// 		// Calculate and display discounted amount
// 		calculateDiscount();
// 	});

// 	// Recalculate when amount changes
// 	$('#ussdbillAmount').on('input', calculateDiscount);
// });

function addDiscount() {
	const BillAmount = document.getElementById("billAmount");
	const DiscountAmount = document.getElementById("discount-amount");
	const discountType = document.getElementById("discount-type").innerHTML.trim(); // "percentage" or "fixed"

	const billValue = parseFloat(BillAmount.value) || 0;
	const discountValue = parseFloat(document.getElementById("discount-value").innerHTML) || 0;
	const minPurchaseAmount = parseFloat(document.getElementById("min_purchase_amount").value) || 0;
	const maxPurchaseAmount = parseFloat(document.getElementById("max_purchase_amount").value) || Infinity; // Default to unlimited

	let calculatedDiscount = 0;

	// Apply discount only if the bill value is within min & max range
	if (billValue >= minPurchaseAmount && billValue <= maxPurchaseAmount) {
		if (discountType === "percentage") {
			calculatedDiscount = `${(billValue * discountValue) / 100} %`;
		} else if (discountType === "fixed") {
			calculatedDiscount = `K${discountValue}`;
		}

		// Ensure the discount does not exceed the bill amount
		calculatedDiscount = Math.min(calculatedDiscount, billValue);
	}

	// Update the displayed discount amount
	DiscountAmount.innerText = 'K ' + (billValue - calculatedDiscount).toFixed(2);
}

/**
 * Dynamically update the discount amount based on the bill amount and minimum purchase amount
 */
function addDiscount() {
	const BillAmount = document.getElementById("billAmount");
	const DiscountAmount = document.getElementById("discount-amount");
	const billValue = parseFloat(BillAmount.value) || 0; // Ensure it's a number
	const discountValue = parseFloat(document.getElementById("discount-value").innerHTML) || 0; // Ensure it's a number
	const minPurchaseAmount = parseFloat(document.getElementById("min_purchase_amount").value) || 0; // Ensure it's a number


	if (billValue >= minPurchaseAmount) {
		DiscountAmount.innerText = 'K ' + (billValue - discountValue).toFixed(2); // Format to 2 decimal places
	} else {
		DiscountAmount.innerText = 'K ' + billValue.toFixed(2); // Format to 2 decimal places
	}
}

/**
 * Dynamically update the provider logo based on the mobile number entered
 */
function updateProvider() {
	const mobileNumber = document.getElementById('mobile_number').value;
	const providerLogo = document.getElementById('provider-logo');
	const hiddenProvider = document.getElementById('hidden-provider');
	const noticeText = document.getElementById('notice-text');
	const noticeMomoNumber = document.getElementById('notice-m-id');

	if (mobileNumber.startsWith('096') || mobileNumber.startsWith('076')) {
		providerLogo.src = '/static/images/logos/mtn.png';
		providerLogo.alt = 'mtn Mobile Money logo';
		providerLogo.style.display = 'block';
		hiddenProvider.value = 'mtn';

		if (mobileNumber.length === 10) {
			noticeMomoNumber.innerText = mobileNumber;
			noticeText.style.display = 'block';
		}

	} else if (mobileNumber.startsWith('097') || mobileNumber.startsWith('077')) {
		providerLogo.src = '/static/images/logos/airtel.png';
		providerLogo.alt = 'Airtel Money logo';
		noticeMomoNumber.innerText = mobileNumber;
		providerLogo.style.display = 'block';
		hiddenProvider.value = 'airtel';
		if (mobileNumber.length === 10) {
			noticeText.style.display = 'block';
		}
	} else {
		providerLogo.style.display = 'none';
		hiddenProvider.value = 'none';
		noticeText.style.display = 'none';
	}
}

/**
 * Handle form submission for Pay Now
 * @param {*} event
 */
async function handleSubmit(event, checkPayLater = false) {
	event.preventDefault(); // Prevent default form submission

	const form = event.target;
	const formData = new FormData(form);

	// Get the clicked button
	const submitButton = event.submitter;

	// Check the pay later checkbox if required
	if (checkPayLater) {
		const payLaterCheckbox = form.querySelector('#pay_later');
		if (!payLaterCheckbox || !payLaterCheckbox.checked) {
			alert('Please agree to the terms by checking the Pay Later Agreement box.');
			return; // Prevent submission
		}
	}

	submitButton.disabled = true;

	try {
		const response = await fetch(form.action, {
			method: 'POST',
			body: formData,
			headers: {
				'X-Requested-With': 'XMLHttpRequest', // Indicates AJAX request
			},
		});
		submitButton.disabled = false;
		if (response.ok) {
			const data = await response.json();
			if (data.success) {
				window.location.href = data.success_url;
			} else {
				window.location.href = data.fail_url;
			}
		} else {
			alert('An error occurred while processing your request. Try again later!');
		}
	} catch (error) {
		submitButton.disabled = false;
		alert('An error occurred. Please try again later.');
	}
}

/**
 * redirect to previous page
 */
function goBack() {
	window.history.back();
}


/**
 * go to home page
 */
function goToHome() {
	window.location.href = "/";
}
// copy link to clipboard
function copyToClipboard(link) {
	navigator.clipboard.writeText(link).then(() => {
		alert("Link copied to clipboard!");
	}).catch(err => {
		alert("Failed to copy the link. Please try again.");
	});
}


/**
 * verify withdrawal amount
 */
function verifyWithdrawal() {
	const withdrawAmount = document.getElementById("withdraw-amount");
	const availableBalance = parseFloat(document.getElementById("available-balance").innerHTML) || 0; // Ensure it's a number
	const withdrawValue = parseFloat(withdrawAmount.value) || 0; // Ensure it's a number
	const withdrawBtn = document.getElementById("withdraw-btn");

	var totalBills = document.getElementById("total-bills").innerText;
	var amountInput = document.getElementById("withdraw-amount");

	var maxAmount = availableBalance - totalBills;
	amountInput.value = maxAmount;
	amountInput.max = maxAmount;

	amountInput.addEventListener("input", function () {
		if (parseFloat(amountInput.value) > maxAmount) {
			amountInput.value = maxAmount;
		}
	});

	if (withdrawValue > availableBalance) {
		withdrawBtn.disabled = true;
		withdrawAmount.setCustomValidity("Insufficient funds");
	} else {
		withdrawBtn.disabled = false;
		withdrawAmount.setCustomValidity("");
	}
}

const deleteButton = document.getElementById('delete-doc');

if (deleteButton) {
	deleteButton.addEventListener('click', function (event) {
		event.preventDefault();

		if (confirm('Are you sure you want to delete this document?')) {
			const deleteForm = document.getElementById('delete-form');
			if (deleteForm) {
				deleteForm.submit();
			} else {
				console.warn('Delete form not found.');
			}
		} else {
			console.log('User cancelled deletion');
		}
	});
}

const setPaidButton = document.getElementById('set-paid');

if (setPaidButton) {
	setPaidButton.addEventListener('click', function (event) {
		// Prevent the default form submission
		event.preventDefault();

		// Show the confirmation dialog
		if (confirm('Confirm Document Status update?')) {
			document.getElementById('status-update').submit(); // Submit the form
		} else {
			return false; // User cancelled, do not submit the form
		}
	});
}