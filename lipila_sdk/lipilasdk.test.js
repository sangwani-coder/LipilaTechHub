describe('LipilaSDK', () => {
    let sdk;

    beforeEach(() => {
        document.body.innerHTML = `<div id="test-container"></div>`;
        sdk = new LipilaSDK('http://localhost:8000/submit_bill_collection/');
    });

    test('updates provider logo based on mobile number', () => {
        sdk.renderForm('test-container');
        
        const mobileInput = document.getElementById('mobile_number');
        const providerLogo = document.getElementById('provider-logo');
        const hiddenProvider = document.getElementById('hidden-provider');

        mobileInput.value = '0961234567'; // MTN number
        mobileInput.dispatchEvent(new Event('input'));
        
        expect(providerLogo.src).toContain('mtn.png');
        expect(hiddenProvider.value).toBe('mtn');
        expect(providerLogo.style.display).toBe('block');

        mobileInput.value = '0971234567'; // Airtel number
        mobileInput.dispatchEvent(new Event('input'));

        expect(providerLogo.src).toContain('airtel.png');
        expect(hiddenProvider.value).toBe('airtel');
        expect(providerLogo.style.display).toBe('block');
    });
});
