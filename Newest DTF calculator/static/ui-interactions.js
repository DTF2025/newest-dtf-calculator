// UI Interaction Enhancements - Additive Only
// This script adds visual enhancements without modifying existing functionality

(function() {
    'use strict';

    // Only add enhancements, do not modify existing behavior
    
    // Scroll Reveal Animation
    function initScrollReveal() {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('ui-visible');
                }
            });
        }, {
            threshold: 0.1,
            rootMargin: '0px 0px -50px 0px'
        });

        // Add scroll reveal to cards and sections
        document.querySelectorAll('.card, .alert, .table').forEach(el => {
            el.classList.add('ui-scroll-reveal');
            observer.observe(el);
        });
    }

    // Ripple Effect on Buttons (additive only)
    function initRippleEffect() {
        document.addEventListener('click', function(e) {
            const btn = e.target.closest('.btn');
            if (!btn) return;

            const ripple = document.createElement('span');
            ripple.classList.add('ui-ripple');
            
            const rect = btn.getBoundingClientRect();
            const size = Math.max(rect.width, rect.height);
            const x = e.clientX - rect.left - size / 2;
            const y = e.clientY - rect.top - size / 2;
            
            ripple.style.cssText = `
                position: absolute;
                width: ${size}px;
                height: ${size}px;
                top: ${y}px;
                left: ${x}px;
                border-radius: 50%;
                background: rgba(255, 255, 255, 0.5);
                transform: scale(0);
                animation: ui-ripple-animation 0.6s ease-out;
                pointer-events: none;
            `;
            
            // Ensure button has position relative for ripple positioning
            const currentPosition = window.getComputedStyle(btn).position;
            if (currentPosition === 'static') {
                btn.style.position = 'relative';
            }
            btn.style.overflow = 'hidden';
            
            btn.appendChild(ripple);
            
            setTimeout(() => ripple.remove(), 600);
        });
    }

    // Add CSS for ripple animation
    function addRippleCSS() {
        const style = document.createElement('style');
        style.textContent = `
            @keyframes ui-ripple-animation {
                to {
                    transform: scale(4);
                    opacity: 0;
                }
            }
            .ui-ripple {
                z-index: 1000;
            }
        `;
        document.head.appendChild(style);
    }

    // Parallax effect for hero sections (icons disabled to prevent floating)
    function initParallax() {
        const parallaxElements = document.querySelectorAll('.hero-section');
        
        if (parallaxElements.length === 0) return;
        
        window.addEventListener('scroll', () => {
            const scrolled = window.pageYOffset;
            
            parallaxElements.forEach(el => {
                const speed = el.dataset.parallaxSpeed || 0.5;
                const yPos = -(scrolled * speed);
                el.style.transform = `translateY(${yPos}px)`;
            });
        }, { passive: true });
    }

    // Enhanced form validation feedback (visual only)
    function initFormEnhancements() {
        document.querySelectorAll('input, select, textarea').forEach(field => {
            field.addEventListener('blur', function() {
                if (this.checkValidity && !this.checkValidity()) {
                    this.classList.add('ui-invalid');
                } else {
                    this.classList.remove('ui-invalid');
                }
            });
            
            field.addEventListener('input', function() {
                if (this.checkValidity && this.checkValidity()) {
                    this.classList.add('ui-valid');
                    this.classList.remove('ui-invalid');
                }
            });
        });
    }

    // Add validation CSS
    function addValidationCSS() {
        const style = document.createElement('style');
        style.textContent = `
            .ui-invalid {
                border-color: #dc3545 !important;
                box-shadow: 0 0 0 0.2rem rgba(220, 53, 69, 0.25) !important;
                animation: ui-shake 0.3s;
            }
            .ui-valid {
                border-color: #198754 !important;
                box-shadow: 0 0 0 0.2rem rgba(25, 135, 84, 0.25) !important;
            }
            @keyframes ui-shake {
                0%, 100% { transform: translateX(0); }
                25% { transform: translateX(-5px); }
                75% { transform: translateX(5px); }
            }
        `;
        document.head.appendChild(style);
    }

    // Number counter animation
    function initNumberCounters() {
        const counters = document.querySelectorAll('.ui-counter');
        
        counters.forEach(counter => {
            const target = parseInt(counter.innerText);
            const duration = 1000;
            const increment = target / (duration / 16);
            let current = 0;
            
            const timer = setInterval(() => {
                current += increment;
                if (current >= target) {
                    counter.innerText = target;
                    clearInterval(timer);
                } else {
                    counter.innerText = Math.floor(current);
                }
            }, 16);
        });
    }

    // Smooth anchor scrolling (additive)
    function initSmoothScroll() {
        document.querySelectorAll('a[href^="#"]').forEach(anchor => {
            anchor.addEventListener('click', function (e) {
                const href = this.getAttribute('href');
                if (href === '#') return;
                
                const target = document.querySelector(href);
                if (target) {
                    e.preventDefault();
                    target.scrollIntoView({
                        behavior: 'smooth',
                        block: 'start'
                    });
                }
            });
        });
    }

    // Loading state for forms
    function initFormLoading() {
        document.querySelectorAll('form').forEach(form => {
            form.addEventListener('submit', function() {
                const submitBtn = this.querySelector('[type="submit"]');
                if (submitBtn && !submitBtn.disabled) {
                    submitBtn.classList.add('ui-loading');
                    // Don't disable button - just add visual feedback
                    const originalContent = submitBtn.innerHTML;
                    submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>' + originalContent;
                }
            });
        });
    }

    // Tooltip enhancement
    function enhanceTooltips() {
        const tooltips = document.querySelectorAll('[data-bs-toggle="tooltip"]');
        tooltips.forEach(el => {
            el.addEventListener('mouseenter', function() {
                this.style.transition = 'transform 0.2s';
                this.style.transform = 'scale(1.05)';
            });
            el.addEventListener('mouseleave', function() {
                this.style.transform = 'scale(1)';
            });
        });
    }

    // Initialize all enhancements when DOM is ready
    function init() {
        addRippleCSS();
        addValidationCSS();
        initScrollReveal();
        initRippleEffect();
        // Parallax disabled to prevent floating icons
        // initParallax();
        initFormEnhancements();
        initNumberCounters();
        initSmoothScroll();
        initFormLoading();
        enhanceTooltips();
    }

    // Wait for DOM to be ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

    // Re-initialize on dynamic content changes (for SPAs)
    if (typeof MutationObserver !== 'undefined') {
        const observer = new MutationObserver((mutations) => {
            mutations.forEach((mutation) => {
                if (mutation.addedNodes.length) {
                    setTimeout(initScrollReveal, 100);
                    setTimeout(initFormEnhancements, 100);
                }
            });
        });
        
        observer.observe(document.body, {
            childList: true,
            subtree: true
        });
    }
})();