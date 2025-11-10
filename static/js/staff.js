// Staff Portal JavaScript - FIXED VERSION
document.addEventListener('DOMContentLoaded', function() {
    console.log('Staff JavaScript loaded - FIXED VERSION');

    // Sidebar Elements
    const sidebar = document.getElementById('sidebar');
    const mainContent = document.getElementById('mainContent');
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebarClose = document.getElementById('sidebarClose');
    const sidebarOverlay = document.getElementById('sidebarOverlay');

    // Toggle sidebar function
    function toggleSidebar() {
        console.log('Toggling sidebar');
        sidebar.classList.toggle('expanded');
        mainContent.classList.toggle('sidebar-expanded');
        sidebarToggle.classList.toggle('expanded');
        
        // Save state to localStorage
        const isExpanded = sidebar.classList.contains('expanded');
        localStorage.setItem('staffSidebarExpanded', isExpanded);
    }

    // Initialize sidebar state from localStorage
    function initSidebar() {
        const savedState = localStorage.getItem('staffSidebarExpanded');
        console.log('Saved sidebar state:', savedState);
        if (savedState === 'true') {
            sidebar.classList.add('expanded');
            mainContent.classList.add('sidebar-expanded');
            sidebarToggle.classList.add('expanded');
        }
    }

    // Mobile sidebar functions
    function openMobileSidebar() {
        console.log('Opening mobile sidebar');
        sidebar.classList.add('mobile-open');
        sidebarOverlay.classList.add('mobile-open');
        document.body.style.overflow = 'hidden';
    }

    function closeMobileSidebar() {
        console.log('Closing mobile sidebar');
        sidebar.classList.remove('mobile-open');
        sidebarOverlay.classList.remove('mobile-open');
        document.body.style.overflow = '';
    }

    // Event listeners for sidebar
    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', function() {
            console.log('Sidebar toggle clicked');
            if (window.innerWidth <= 768) {
                openMobileSidebar();
            } else {
                toggleSidebar();
            }
        });
    }

    if (sidebarClose) {
        sidebarClose.addEventListener('click', closeMobileSidebar);
    }

    if (sidebarOverlay) {
        sidebarOverlay.addEventListener('click', closeMobileSidebar);
    }

    // User dropdown functionality
    const userDropdownBtn = document.getElementById('userDropdownBtn');
    const userDropdown = document.getElementById('userDropdown');

    if (userDropdownBtn && userDropdown) {
        userDropdownBtn.addEventListener('click', function(e) {
            e.stopPropagation();
            console.log('User dropdown clicked');
            userDropdown.classList.toggle('show');
        });

        // Close dropdown when clicking outside
        document.addEventListener('click', function() {
            userDropdown.classList.remove('show');
        });
    }

    // FIXED: Navigation dropdown functionality
    function initNavigationDropdowns() {
        const dropdownToggles = document.querySelectorAll('.has-dropdown > .nav-link');
        console.log('Found dropdown toggles:', dropdownToggles.length);
        
        dropdownToggles.forEach(toggle => {
            toggle.addEventListener('click', function(e) {
                // Only prevent default for dropdown toggles, not regular links
                if (this.getAttribute('href') === '#') {
                    e.preventDefault();
                }
                
                console.log('Nav dropdown clicked');
                
                const parentItem = this.parentElement;
                console.log('Parent item:', parentItem);
                
                // Check if this dropdown is already active
                const isActive = parentItem.classList.contains('active');
                
                // Close all dropdowns first
                closeAllDropdowns();
                
                // If this dropdown wasn't active, open it
                if (!isActive) {
                    parentItem.classList.add('active');
                    console.log('Opened dropdown');
                }
            });
        });

        // Close dropdowns when clicking outside
        document.addEventListener('click', function(e) {
            if (!e.target.closest('.has-dropdown')) {
                closeAllDropdowns();
            }
        });

        // Close all dropdowns function
        function closeAllDropdowns() {
            dropdownToggles.forEach(toggle => {
                const parentItem = toggle.parentElement;
                parentItem.classList.remove('active');
            });
        }
    }

    // Handle window resize
    function handleResize() {
        console.log('Window resized:', window.innerWidth);
        if (window.innerWidth > 768) {
            closeMobileSidebar();
            // Ensure sidebar is in correct state for desktop
            const savedState = localStorage.getItem('staffSidebarExpanded');
            if (savedState === 'true') {
                sidebar.classList.add('expanded');
                mainContent.classList.add('sidebar-expanded');
                sidebarToggle.classList.add('expanded');
            } else {
                sidebar.classList.remove('expanded');
                mainContent.classList.remove('sidebar-expanded');
                sidebarToggle.classList.remove('expanded');
            }
        } else {
            // On mobile, collapse sidebar by default
            if (!sidebar.classList.contains('mobile-open')) {
                sidebar.classList.remove('expanded');
                mainContent.classList.remove('sidebar-expanded');
                sidebarToggle.classList.remove('expanded');
            }
        }
    }

    // Notification bell click
    const notificationBtn = document.querySelector('.notification-btn');
    if (notificationBtn) {
        notificationBtn.addEventListener('click', function() {
            console.log('Notifications clicked');
            // TODO: Implement notification panel
        });
    }

    // Auto-hide messages after 5 seconds
    const messages = document.querySelectorAll('.alert');
    messages.forEach(message => {
        setTimeout(() => {
            message.style.opacity = '0';
            message.style.transition = 'opacity 0.5s ease';
            setTimeout(() => {
                if (message.parentElement) {
                    message.remove();
                }
            }, 500);
        }, 5000);
    });

    // Add active state to current page
    function setActivePage() {
        const currentPath = window.location.pathname;
        const navLinks = document.querySelectorAll('.nav-link[href]');
        
        navLinks.forEach(link => {
            if (link.getAttribute('href') === currentPath) {
                link.classList.add('active');
                
                // If it's in a dropdown, open the parent
                const dropdownParent = link.closest('.nav-dropdown');
                if (dropdownParent) {
                    const parentItem = dropdownParent.closest('.has-dropdown');
                    if (parentItem) {
                        parentItem.classList.add('active');
                    }
                }
            }
        });
    }

    // Keyboard shortcuts
    document.addEventListener('keydown', function(e) {
        // Ctrl/Cmd + B to toggle sidebar
        if ((e.ctrlKey || e.metaKey) && e.key === 'b') {
            e.preventDefault();
            toggleSidebar();
        }
        
        // Escape to close modals/dropdowns
        if (e.key === 'Escape') {
            if (userDropdown) userDropdown.classList.remove('show');
            closeMobileSidebar();
            
            // Close nav dropdowns
            const dropdownToggles = document.querySelectorAll('.has-dropdown');
            dropdownToggles.forEach(item => {
                item.classList.remove('active');
            });
        }
    });

    // Initialize everything
    initSidebar();
    initNavigationDropdowns();
    setActivePage();
    window.addEventListener('resize', handleResize);
    handleResize(); // Initial check

    console.log('Staff Portal JavaScript initialized successfully');
});