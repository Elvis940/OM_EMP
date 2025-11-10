// Admin Dashboard JavaScript - Fixed Sidebar with Toggle
document.addEventListener('DOMContentLoaded', function() {
    // Elements
    const sidebar = document.getElementById('sidebar');
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebarClose = document.getElementById('sidebarClose');
    const sidebarOverlay = document.getElementById('sidebarOverlay');
    const mainContent = document.querySelector('.main-content');
    const userMenuBtn = document.getElementById('userMenuBtn');
    const userDropdown = document.getElementById('userDropdown');

    // Check if sidebar state is saved
    const isSidebarExpanded = localStorage.getItem('sidebarExpanded') === 'true';
    
    // Initialize sidebar state
    if (isSidebarExpanded) {
        expandSidebar();
    } else {
        collapseSidebar();
    }

    // Sidebar toggle functionality
    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', function() {
            if (window.innerWidth > 768) {
                // Desktop toggle
                if (sidebar.classList.contains('expanded')) {
                    collapseSidebar();
                } else {
                    expandSidebar();
                }
            } else {
                // Mobile toggle
                sidebar.classList.add('mobile-open');
                sidebarOverlay.classList.add('mobile-open');
                document.body.style.overflow = 'hidden';
            }
        });
    }

    // Close sidebar on mobile
    if (sidebarClose) {
        sidebarClose.addEventListener('click', closeMobileSidebar);
    }

    // Close sidebar when clicking overlay
    if (sidebarOverlay) {
        sidebarOverlay.addEventListener('click', closeMobileSidebar);
    }

    function expandSidebar() {
        sidebar.classList.add('expanded');
        mainContent.classList.add('sidebar-expanded');
        sidebarToggle.classList.add('expanded');
        localStorage.setItem('sidebarExpanded', 'true');
    }

    function collapseSidebar() {
        sidebar.classList.remove('expanded');
        mainContent.classList.remove('sidebar-expanded');
        sidebarToggle.classList.remove('expanded');
        localStorage.setItem('sidebarExpanded', 'false');
        
        // Close all dropdowns when collapsing
        document.querySelectorAll('.has-dropdown').forEach(dropdown => {
            dropdown.classList.remove('active');
        });
    }

    function closeMobileSidebar() {
        sidebar.classList.remove('mobile-open');
        sidebarOverlay.classList.remove('mobile-open');
        document.body.style.overflow = '';
    }

    // User dropdown toggle
    if (userMenuBtn && userDropdown) {
        userMenuBtn.addEventListener('click', function(e) {
            e.stopPropagation();
            userDropdown.classList.toggle('show');
        });

        // Close user dropdown when clicking outside
        document.addEventListener('click', function() {
            userDropdown.classList.remove('show');
        });
    }

    // Navigation dropdowns
    const navDropdowns = document.querySelectorAll('.has-dropdown');
    navDropdowns.forEach(dropdown => {
        dropdown.addEventListener('click', function(e) {
            if (window.innerWidth > 768 && sidebar.classList.contains('expanded')) {
                e.preventDefault();
                this.classList.toggle('active');
            } else if (window.innerWidth <= 768) {
                e.preventDefault();
                this.classList.toggle('active');
            }
        });
    });

    // Close sidebar when clicking on non-dropdown links (mobile)
    document.querySelectorAll('.nav-link:not(.has-dropdown)').forEach(link => {
        link.addEventListener('click', function() {
            if (window.innerWidth <= 768) {
                closeMobileSidebar();
            }
        });
    });

    // Handle window resize
    window.addEventListener('resize', function() {
        if (window.innerWidth > 768) {
            closeMobileSidebar();
        } else {
            // On mobile, always show expanded sidebar when open
            if (sidebar.classList.contains('mobile-open')) {
                sidebar.classList.add('expanded');
            }
        }
    });

    // Close dropdowns when clicking outside (mobile)
    document.addEventListener('click', function(e) {
        if (!e.target.closest('.has-dropdown') && window.innerWidth <= 768) {
            navDropdowns.forEach(dropdown => {
                dropdown.classList.remove('active');
            });
        }
    });

    // Touch gestures for mobile sidebar
    let startX = 0;
    let currentX = 0;

    if (sidebarOverlay) {
        sidebarOverlay.addEventListener('touchstart', function(e) {
            startX = e.touches[0].clientX;
        });

        sidebarOverlay.addEventListener('touchmove', function(e) {
            currentX = e.touches[0].clientX;
        });

        sidebarOverlay.addEventListener('touchend', function() {
            const swipeDistance = currentX - startX;
            if (swipeDistance < -50 && sidebar.classList.contains('mobile-open')) {
                closeMobileSidebar();
            }
        });
    }

    // Active link highlighting
    function setActiveLink() {
        const currentPath = window.location.pathname;
        const navLinks = document.querySelectorAll('.nav-link[href]');
        
        navLinks.forEach(link => {
            if (link.getAttribute('href') === currentPath) {
                link.classList.add('active');
                
                // Auto-expand parent dropdown if in collapsed state
                const parentDropdown = link.closest('.nav-dropdown');
                if (parentDropdown) {
                    const dropdownToggle = parentDropdown.previousElementSibling;
                    if (dropdownToggle && dropdownToggle.classList.contains('has-dropdown')) {
                        dropdownToggle.classList.add('active');
                    }
                }
            }
        });
    }

    // Initialize
    setActiveLink();

    // Prevent sidebar content from being visible when collapsed on hover
    sidebar.addEventListener('mouseenter', function() {
        if (window.innerWidth > 768 && !this.classList.contains('expanded')) {
            this.style.overflow = 'visible';
        }
    });

    sidebar.addEventListener('mouseleave', function() {
        if (window.innerWidth > 768 && !this.classList.contains('expanded')) {
            this.style.overflow = 'hidden';
        }
    });
});

// Utility function to handle sidebar state across page loads
function getSidebarState() {
    return localStorage.getItem('sidebarExpanded') === 'true';
}

function setSidebarState(expanded) {
    localStorage.setItem('sidebarExpanded', expanded.toString());
}