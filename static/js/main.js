(function ($) {

	var $window = $(window),
		$body = $('body');

	// Breakpoints.
	breakpoints({
		xlarge: ['1281px', '1680px'],
		large: ['981px', '1280px'],
		medium: ['737px', '980px'],
		small: [null, '736px']
	});

	// Play initial animations on page load.
	$window.on('load', function () {
		window.setTimeout(function () {
			$body.removeClass('is-preload');
		}, 100);
	});

	// Dropdowns.
	$('#nav > ul').dropotron({
		offsetY: -22,
		mode: 'fade',
		noOpenerFade: true,
		speed: 300,
		detach: false
	});

	// Nav.

	// Title Bar.
	$(
		'<div id="titleBar">' +
		'<a href="#navPanel" class="toggle"></a>' +
		'<span class="title">' + $('#logo').html() + '</span>' +
		'</div>'
	)
		.appendTo($body);

	// Panel.
	$(
		'<div id="navPanel">' +
		'<nav>' +
		$('#nav').navList() +
		'</nav>' +
		'</div>'
	)
		.appendTo($body)
		.panel({
			delay: 500,
			hideOnClick: true,
			hideOnSwipe: true,
			resetScroll: true,
			resetForms: true,
			side: 'left',
			target: $body,
			visibleClass: 'navPanel-visible'
		});

})(jQuery);

// document.addEventListener("DOMContentLoaded", function () {

// Dynamically update the discount amount based on the bill amount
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

// Dynamically update the provider logo based on the mobile number
function updateProvider() {
	const mobileNumber = document.getElementById('mobile_number').value;
	const providerLogo = document.getElementById('provider-logo');
	const hiddenProvider = document.getElementById('hidden-provider');
	const noticeText = document.getElementById('notice-text');
	const noticeMomoNumber = document.getElementById('notice-m-id');

	if (mobileNumber.startsWith('096') || mobileNumber.startsWith('076')) {
		providerLogo.src = '/static/lipila/images/logos/mtn.png';
		providerLogo.alt = 'mtn Mobile Money logo';
		providerLogo.style.display = 'block';
		hiddenProvider.value = 'mtn';

		if (mobileNumber.length === 10) {
			noticeMomoNumber.innerText = mobileNumber;
			noticeText.style.display = 'block';
		}

	} else if (mobileNumber.startsWith('097') || mobileNumber.startsWith('077')) {
		providerLogo.src = '/static/lipila/images/logos/airtel.png';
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

// Handle form submission
async function handleSubmit(event) {
	event.preventDefault(); // Prevent default form submission

	const form = event.target;
	const formData = new FormData(form);

	// Get the clicked button
	const submitButton = event.submitter;
	const loader = submitButton.querySelector('.loader');

	loader.style.display = 'inline-block';
	submitButton.disabled = true;

	try {
		const response = await fetch(form.action, {
			method: 'POST',
			body: formData,
			headers: {
				'X-Requested-With': 'XMLHttpRequest', // Indicates AJAX request
			},
		});

		loader.style.display = 'none';
		submitButton.disabled = false;

		if (response.ok) {
			const data = await response.json();
			if (data.success) {
				window.location.href = data.success_url; // Redirect to success URL
			} else {
				window.location.href = data.fail_url; // Redirect to failure URL
			}
		} else {
			alert('An error occurred while processing your request.');
		}
	} catch (error) {
		loader.style.display = 'none';
		submitButton.disabled = false;
		alert('An error occurred. Please try again later.');
	}
}

// Handle form submission for Pay Later
async function handleLplSubmit(event) {
	event.preventDefault(); // Prevent default form submission

	const form = event.target;
	const formData = new FormData(form);

	// Get the clicked button
	const submitButton = event.submitter;
	const loader = submitButton.querySelector('.loader');

	// Get the checkbox
	const payLaterCheckbox = form.querySelector('#pay_later');

	// Check if the checkbox is checked
	if (!payLaterCheckbox || !payLaterCheckbox.checked) {
		alert('Please agree to the terms by checking the Pay Later Agreement box.');
		return; // Prevent submission
	}

	loader.style.display = 'inline-block';
	submitButton.disabled = true;

	try {
		const response = await fetch(form.action, {
			method: 'POST',
			body: formData,
			headers: {
				'X-Requested-With': 'XMLHttpRequest', // Indicates AJAX request
			},
		});

		loader.style.display = 'none';
		submitButton.disabled = false;

		if (response.ok) {
			const data = await response.json();
			if (data.success) {
				window.location.href = data.success_url; // Redirect to success URL
			} else {
				window.location.href = data.fail_url; // Redirect to failure URL
			}
		} else {
			alert('An error occurred while processing your request.');
		}
	} catch (error) {
		loader.style.display = 'none';
		submitButton.disabled = false;
		alert('An error occurred. Please try again later.');
	}
}


// redirect to previous page
function goBack() {
	window.history.back();
}

// copy link to clipboard
function copyToClipboard(link) {
	navigator.clipboard.writeText(link).then(() => {
		alert("Invoice Payment link copied to clipboard!");
	}).catch(err => {
		alert("Failed to copy the link. Please try again.");
		console.error("Error copying to clipboard:", err);
	});
}


// verify withdrawal amount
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
