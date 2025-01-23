
document.addEventListener('DOMContentLoaded', function () {
    const selectedItemsList = document.getElementById('selected-items-list');
    const momoItemsJsonInput = document.getElementById('momo-items-json');
    const cashItemsJsonInput = document.getElementById('cash-items-json');
    const itemsTotalCost = document.getElementById('total-item-cost');

    function gatherSelectedItems() {
        const items = [];
        selectedItemsList.querySelectorAll('li').forEach(item => {
            const itemText = item.textContent;
            const [name, priceAndQuantity] = itemText.split(' - K');
            const [price, quantity] = priceAndQuantity.split(' x ');
            const itemTotal = parseFloat(price) * parseInt(quantity);

            items.push({
                name: name.trim(),
                price: parseFloat(price.trim()),
                quantity: parseInt(quantity.trim()),
                itemTotal: itemTotal
            });
        });
        return items;
    }

    // Add event listeners for checkout buttons
    document.getElementById('cash-checkout-button').addEventListener('click', () => {
        cashItemsJsonInput.value = JSON.stringify(gatherSelectedItems());
    });

    document.getElementById('momo-checkout-button').addEventListener('click', () => {
        momoItemsJsonInput.value = JSON.stringify(gatherSelectedItems());
    });
});

function updateCustomerChange() {

    const totalAmount = parseFloat(document.getElementById('total-cash-amount').value);
    const cashAmount = parseFloat(document.getElementById('cash-amount').value);
    const customerChange = cashAmount - totalAmount;
    document.getElementById('customer-change').value = customerChange.toFixed(2);
}

function updatePaymentButtons() {
    const selectedItemsList = document.getElementById('selected-items-list');
    const cashCheckoutButton = document.getElementById('cash-checkout-button');
    const momoCheckoutButton = document.getElementById('momo-checkout-button');

    if (selectedItemsList.children.length === 0) {
        cashCheckoutButton.disabled = true;
        momoCheckoutButton.disabled = true;
    } else {
        cashCheckoutButton.disabled = false;
        momoCheckoutButton.disabled = false;
    }
}

document.addEventListener('DOMContentLoaded', function () {
    const productItems = document.querySelectorAll('.product-list li');
    const selectedItemsList = document.getElementById('selected-items-list');
    const totalAmountSpan = document.getElementById('totalAmount');
    const totalInput = document.getElementById('total-amount');
    const totalCashInput = document.getElementById('total-cash-amount');

    let total = 0;

    productItems.forEach(item => {
        item.addEventListener('click', () => {
            const name = item.getAttribute('data-name');
            const price = parseFloat(item.getAttribute('data-price'));

            const quantity = prompt(`Enter quantity for ${name}:`, 1);
            if (quantity && !isNaN(quantity) && quantity > 0) {
                const itemTotal = price * quantity;

                // Add to selected items list
                const li = document.createElement('li');
                li.textContent = `${name} - K${price.toFixed(2)} x ${quantity} = K${itemTotal.toFixed(2)}`;
                li.setAttribute('data-item-total', itemTotal); // Store item total
                selectedItemsList.appendChild(li);

                updatePaymentButtons();

                // Update total
                total += itemTotal;
                updateTotalDisplay();
            }
        });
    });

    selectedItemsList.addEventListener('click', function (event) {
        if (event.target.tagName === 'LI') {
            const itemTotal = parseFloat(event.target.getAttribute('data-item-total'));

            // Subtract the item total from the overall total
            total -= itemTotal;
            updateTotalDisplay();

            selectedItemsList.removeChild(event.target);
            updatePaymentButtons();
        }
    });

    function updateTotalDisplay() {
        totalAmountSpan.textContent = total.toFixed(2);
        totalInput.value = total.toFixed(2);
        totalCashInput.value = total.toFixed(2);
    }

    updatePaymentButtons();
});

