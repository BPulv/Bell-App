// Mobile detection script
(function() {
    if (window.innerWidth <= 768 || /Mobi|Android/i.test(navigator.userAgent)) {
        document.documentElement.classList.add('is-mobile');
    }
})();