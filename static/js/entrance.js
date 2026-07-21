document.addEventListener('DOMContentLoaded', () => {
    // Check if we are on the page with entrance
    const entranceSection = document.querySelector('.entrance-section');
    const scrollContainer = document.querySelector('.entrance-scroll-container');
    const mainContent = document.querySelector('.main-app-content');
    
    if (!entranceSection || !scrollContainer || !mainContent) return;

    // Check if animation has already played in this session
    if (sessionStorage.getItem('animationPlayed') === 'true') {
        // Skip animation: hide entrance container and unhide main content
        scrollContainer.style.display = 'none';
        mainContent.style.display = 'block';
        mainContent.style.opacity = '1';
        return; // Exit script since animation shouldn't play
    }

    // Set item to prevent future plays this session
    sessionStorage.setItem('animationPlayed', 'true');

    // Register plugins
    gsap.registerPlugin(ScrollTrigger);

    // Timeline for the cinematic scroll sequence
    const tl = gsap.timeline({
        scrollTrigger: {
            trigger: '.entrance-scroll-container',
            start: 'top top',
            end: 'bottom bottom',
            scrub: 1, // smooth scrubbing
            pin: '.entrance-section', // Pin the entrance view
            // onLeave: () => {
            //     gsap.set('.entrance-section', {display: 'none'});
            // },
            // onEnterBack: () => {
            //     gsap.set('.entrance-section', {display: 'flex'});
            // }
        }
    });

    // Initial setups
    gsap.set('.entrance-car', { xPercent: -200, scale: 0.8 });
    gsap.set('.parking-icon', { opacity: 0, scale: 0, y: 50 });
    gsap.set('.main-app-content', { opacity: 0, y: 100, display: 'none' });

    // Step 1: Car driving through city
    // Text fades out
    tl.to('.intro-text-overlay, .scroll-indicator', { opacity: 0, duration: 1, display: 'none', ease: 'power1.inOut' })
      .to('.entrance-car', { xPercent: 50, duration: 3, ease: 'power2.inOut' }, "<")
      .to('.city-bg', { backgroundPosition: "150px bottom", duration: 3, ease: 'none' }, "<");

    // Step 2: Parking icons appear on buildings
    tl.to('.parking-icon', {
        opacity: 1,
        scale: 1,
        y: 0,
        stagger: 0.5,
        duration: 2,
        ease: 'back.out(1.7)'
    });

    // Step 3: Camera zooms into a specific parking slot and everything fades
    tl.to('.entrance-section', {
        scale: 5,
        xPercent: -150, // zoom towards the parking icon 2
        yPercent: -100,
        opacity: 0,
        duration: 3,
        ease: 'power3.inOut'
    }, "+=1");

    // Step 4: Transition smoothly into the main application dashboard
    tl.set('.entrance-section', { display: 'none' }) // Hide entrance when done
      .set('.main-app-content', { display: 'block' })
      .to('.main-app-content', { 
          opacity: 1, 
          y: 0, 
          duration: 2, 
          ease: 'power2.out' 
      });

});
