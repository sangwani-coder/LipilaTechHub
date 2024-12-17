

document.addEventListener('DOMContentLoaded', () => {
    const navToggle = document.getElementById('nav-toggle');
    const navLinks = document.getElementById('nav-links');

    if (!navToggle || !navLinks) {
        console.error('navToggle or navLinks element not found');
        return;
    }

    navToggle.addEventListener('click', () => {
        console.log('Toggle button clicked'); // Debugging statement
        navLinks.classList.toggle('show');
        console.log('Class list after toggle:', navLinks.classList); // Check if "show" is being added/removed
    });
});



function showPopup(delay) {
    // Display the popup overlay
    PopUpOverlay.style.display = 'flex';

    // Hide the popup after 5 seconds
    setTimeout(() => {
        PopUpOverlay.style.display = 'none';
    }, delay);
}