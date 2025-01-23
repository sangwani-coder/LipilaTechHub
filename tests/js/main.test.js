/**
 * @jest-environment jsdom
 */

const { screen } = require('@testing-library/dom');
const {addDiscount, updateProvider, copyToClipboard } = require('../../static/js/main');

test('updates discount amount based on bill amount and minimum purchase', () => {
    document.body.innerHTML = `
        <input id="billAmount" value="50" />
        <span id="discount-value">10</span>
        <input id="min_purchase_amount" value="30" />
        <span id="discount-amount"></span>
    `;

    addDiscount();

    const discountAmount = document.getElementById('discount-amount');
    expect(discountAmount.innerText).toBe('K 40.00'); // 50 - 10
});

test('shows full bill amount if below minimum purchase', () => {
    document.body.innerHTML = `
        <input id="billAmount" value="20" />
        <span id="discount-value">10</span>
        <input id="min_purchase_amount" value="30" />
        <span id="discount-amount"></span>
    `;

    addDiscount();

    const discountAmount = document.getElementById('discount-amount');
    expect(discountAmount.innerText).toBe('K 20.00');
});

/**
 * @jest-environment jsdom
 */


test('updates provider to MTN for numbers starting with 096 or 076', () => {
    document.body.innerHTML = `
        <input id="mobile_number" value="0961234567" />
        <img id="provider-logo" />
        <input id="hidden-provider" />
        <div id="notice-text" style="display: none;"></div>
        <div id="notice-m-id"></div>
    `;

    updateProvider();

    const providerLogo = document.getElementById('provider-logo');
    const hiddenProvider = document.getElementById('hidden-provider');
    const noticeText = document.getElementById('notice-text');

    expect(providerLogo.src).toContain('/static/lipila/images/logos/mtn.png');
    expect(hiddenProvider.value).toBe('mtn');
    expect(noticeText.style.display).toBe('block');
});

test('updates provider to Airtel for numbers starting with 097 or 077', () => {
    document.body.innerHTML = `
        <input id="mobile_number" value="0971234567" />
        <img id="provider-logo" />
        <input id="hidden-provider" />
        <div id="notice-text" style="display: none;"></div>
        <div id="notice-m-id"></div>
    `;

    updateProvider();

    const providerLogo = document.getElementById('provider-logo');
    const hiddenProvider = document.getElementById('hidden-provider');
    const noticeText = document.getElementById('notice-text');

    expect(providerLogo.src).toContain('/static/lipila/images/logos/airtel.png');
    expect(hiddenProvider.value).toBe('airtel');
    expect(noticeText.style.display).toBe('block');
});

test('hides provider logo and notice for unsupported numbers', () => {
    document.body.innerHTML = `
        <input id="mobile_number" value="0991234567" />
        <img id="provider-logo" style="display: block;" />
        <input id="hidden-provider" />
        <div id="notice-text" style="display: block;"></div>
    `;

    updateProvider();

    const providerLogo = document.getElementById('provider-logo');
    const hiddenProvider = document.getElementById('hidden-provider');
    const noticeText = document.getElementById('notice-text');

    expect(providerLogo.style.display).toBe('none');
    expect(hiddenProvider.value).toBe('none');
    expect(noticeText.style.display).toBe('none');
});

/**
 * @jest-environment jsdom
 */


test('copies the link to the clipboard and shows alert on success', async () => {
    // Mock clipboard API
    navigator.clipboard = {
        writeText: jest.fn().mockResolvedValueOnce(),
    };

    // Mock alert
    global.alert = jest.fn();

    await copyToClipboard('https://example.com');

    expect(navigator.clipboard.writeText).toHaveBeenCalledWith('https://example.com');
    expect(global.alert).toHaveBeenCalledWith('Link copied to clipboard!');
});
