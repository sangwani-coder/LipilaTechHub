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
// ...existing code...

document.addEventListener('DOMContentLoaded', function () {
    const form = document.querySelector("form")
    if (form) {
        form.addEventListener("submit", function (e) {
            // find the button that submitted the form (fallback to #submitBtn)
            const btn = e.submitter || document.getElementById('submitBtn');
            if (!btn) return;

            // save original state so we can restore later
            if (!btn.dataset.origHtml) {
                btn.dataset.origHtml = btn.innerHTML;
                btn.dataset.origDisabled = String(btn.disabled || false);
                btn.dataset.origClasses = btn.className || '';
            }

            // show processing state
            try {
                // Prefer changing visible text without destroying child elements if possible
                const textNode = btn.querySelector('.btn-text');
                if (textNode) {
                    textNode.textContent = 'Processing...';
                } else {
                    // fallback: replace innerHTML with a minimal processing UI but preserve loader if present
                    const loader = btn.querySelector('.loader');
                    const spinner = btn.querySelector('.spinner-border');
                    let loaderHtml = '';
                    if (loader) loaderHtml = loader.outerHTML;
                    if (spinner) loaderHtml += spinner.outerHTML;
                    btn.innerHTML = 'Processing... ' + loaderHtml;
                }

                // show loader/spinner if present
                const loaderEl = btn.querySelector('.loader');
                if (loaderEl) loaderEl.style.display = 'inline-block';
                const spinnerEl = btn.querySelector('.spinner-border');
                if (spinnerEl) spinnerEl.classList.remove('hidden');

                btn.classList.add('opacity-50', 'cursor-not-allowed');
                btn.disabled = true;
            } catch (err) {
                // if anything goes wrong while toggling UI, ensure we don't break submission
                console.warn('Error setting processing UI', err);
            }
        });
    }
});

async function handleSubmit(event, checkPayLater = false) {
    event.preventDefault(); // Prevent default form submission

    const form = event.target;
    const formData = new FormData(form);

    // Get the clicked button (or fallback)
    const submitButton = event.submitter || document.getElementById('submitBtn');

    // Helper to restore button UI
    function restoreButton(btn) {
        if (!btn) return;
        try {
            // restore saved HTML if present
            if (btn.dataset.origHtml) {
                btn.innerHTML = btn.dataset.origHtml;
                btn.disabled = (btn.dataset.origDisabled === 'true');
                btn.className = btn.dataset.origClasses || '';
                delete btn.dataset.origHtml;
                delete btn.dataset.origDisabled;
                delete btn.dataset.origClasses;
            } else {
                // best-effort restore
                btn.classList.remove('opacity-50', 'cursor-not-allowed');
                btn.disabled = false;
                const loader = btn.querySelector('.loader');
                if (loader) loader.style.display = 'none';
                const spinner = btn.querySelector('.spinner-border');
                if (spinner) spinner.classList.add('hidden');
            }
        } catch (err) {
            console.warn('Error restoring button UI', err);
            // fallback: ensure button is enabled
            btn.disabled = false;
            btn.classList.remove('opacity-50', 'cursor-not-allowed');
        }
    }

    if (submitButton) {
        // make sure button is disabled to prevent double submits
        submitButton.disabled = true;
    }

    try {
        const response = await fetch(form.action, {
            method: 'POST',
            body: formData,
            headers: {
                'X-Requested-With': 'XMLHttpRequest', // Indicates AJAX request
            },
        });

        if (response.ok) {
            const data = await response.json();
            if (data.success) {
                window.location.href = data.success_url;
                return;
            } else {
                window.location.href = data.fail_url;
                return;
            }
        } else {
            // show a friendly error; don't leave the UI stuck in processing
            alert('An error occurred while processing your request. Try again later!');
        }
    } catch (error) {
        console.error('Request failed', error);
        alert('An error occurred. Please try again later.');
    } finally {
        // Always restore the button state so UI doesn't remain in "processing"
        restoreButton(submitButton);
    }
}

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