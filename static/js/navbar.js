/**
 * Navbar interactions: Mobile Menu Toggle & Hide-on-Scroll
 */
document.addEventListener('DOMContentLoaded', () => {
    const navbar = document.getElementById('mainNavbar');
    const mobileToggle = document.getElementById('mobileToggle');
    const mobileMenu = document.getElementById('mobileMenu');

    // Hide on scroll variables
    let lastScrollY = window.scrollY;
    const scrollThreshold = 15;

    // Mobile Toggle click listener
    if (mobileToggle && mobileMenu) {
        mobileToggle.addEventListener('click', () => {
            const isOpen = mobileMenu.classList.contains('is-active');
            if (isOpen) {
                mobileMenu.classList.remove('is-active');
                mobileToggle.setAttribute('aria-expanded', 'false');
                mobileToggle.innerHTML = '&#9776;'; // Hamburger icon
            } else {
                mobileMenu.classList.add('is-active');
                mobileToggle.setAttribute('aria-expanded', 'true');
                mobileToggle.innerHTML = '&times;'; // Close icon
            }
        });

        // Close menu when clicking outside
        document.addEventListener('click', (e) => {
            if (!mobileMenu.contains(e.target) && !mobileToggle.contains(e.target)) {
                mobileMenu.classList.remove('is-active');
                if (mobileToggle) mobileToggle.innerHTML = '&#9776;';
            }
        });
    }

    // Hide-on-scroll implementation
    if (navbar) {
        window.addEventListener('scroll', () => {
            const currentScrollY = window.scrollY;

            // Always show at top of page
            if (currentScrollY <= 50) {
                navbar.classList.remove('nav-hidden');
                lastScrollY = currentScrollY;
                return;
            }

            // Ignore micro-scroll changes
            if (Math.abs(currentScrollY - lastScrollY) < scrollThreshold) {
                return;
            }

            if (currentScrollY > lastScrollY) {
                // Scrolling DOWN -> Hide navbar and close mobile menu if open
                navbar.classList.add('nav-hidden');
                if (mobileMenu && mobileMenu.classList.contains('is-active')) {
                    mobileMenu.classList.remove('is-active');
                    if (mobileToggle) {
                        mobileToggle.setAttribute('aria-expanded', 'false');
                        mobileToggle.innerHTML = '&#9776;';
                    }
                }
            } else {
                // Scrolling UP -> Show navbar
                navbar.classList.remove('nav-hidden');
            }

            lastScrollY = currentScrollY;
        }, { passive: true });
    }
});
