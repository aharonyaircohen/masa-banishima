(() => {
  'use strict';
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  const switcher = document.querySelector('[data-switch]');
  if (switcher) {
    const tabs = Array.from(switcher.querySelectorAll('[role="tab"]'));
    const stage = switcher.closest('.practice-stage');
    const select = (selected, focus = false) => {
      tabs.forEach((tab) => {
        const active = tab === selected;
        const panel = document.getElementById(tab.getAttribute('aria-controls'));
        tab.tabIndex = active ? 0 : -1;
        tab.setAttribute('aria-selected', String(active));
        panel.hidden = !active;
      });
      stage.dataset.phase = selected.id === 'morning-tab' ? 'day' : 'evening';
      if (focus) selected.focus();
    };
    tabs.forEach((tab, index) => {
      const panel = document.getElementById(tab.getAttribute('aria-controls'));
      panel.setAttribute('role', 'tabpanel');
      panel.setAttribute('aria-labelledby', tab.id);
      tab.addEventListener('click', () => select(tab));
      tab.addEventListener('keydown', (event) => {
        const n = tabs.length;
        const next = { ArrowLeft: (index + 1) % n, ArrowRight: (index + n - 1) % n, Home: 0, End: n - 1 }[event.key];
        if (next === undefined) return;
        event.preventDefault();
        select(tabs[next], true);
      });
    });
    select(tabs[0]);
    switcher.hidden = false;
  }

  const ribbon = document.querySelector('.ribbon');
  if ('IntersectionObserver' in window && !reduced.matches) {
    const observer = new IntersectionObserver((changes) => {
      changes.forEach(({isIntersecting, target}) => {
        if (!isIntersecting) return;
        target.classList.add('in-view');
        observer.unobserve(target);
      });
    }, { threshold: 0.12 });
    document.querySelectorAll('[data-reveal], .ribbon').forEach((element) => observer.observe(element));
  } else if (ribbon) {
    ribbon.classList.add('in-view');
  }

  const drift = document.querySelector('[data-drift]');
  if (drift) {
    let ticking = false;
    const update = () => {
      const delta = reduced.matches ? 0 : Math.min(460, Math.max(0, window.scrollY));
      drift.style.setProperty('--drift', `${delta * 0.10}px`);
      ticking = false;
    };
    window.addEventListener('scroll', () => {
      if (!ticking) {
        ticking = true;
        window.requestAnimationFrame(update);
      }
    }, { passive: true });
    if (typeof reduced.addEventListener === 'function') reduced.addEventListener('change', update);
    update();
  }

  const copy = document.querySelector('[data-copy]');
  const link = document.querySelector('[data-link]');
  const status = document.querySelector('[data-copy-status]');
  const nativeShare = document.querySelector('[data-native-share]');
  const canonical = document.querySelector('link[rel="canonical"]');
  if (copy && link && status && canonical) {
    const address = canonical.href;
    const shareTitle = document.querySelector('meta[property="og:title"]');
    const shareData = { title: shareTitle.content, url: address };
    const showLink = () => {
      link.value = address;
      link.hidden = false;
      link.focus();
      link.select();
      status.textContent = 'אפשר להעתיק את הקישור מהשדה.';
    };
    copy.hidden = false;
    copy.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(address);
        link.hidden = true;
        status.textContent = 'הקישור הועתק.';
      } catch {
        showLink();
      }
    });
    if (nativeShare && typeof navigator.share === 'function') {
      nativeShare.hidden = false;
      nativeShare.addEventListener('click', async () => {
        try {
          link.hidden = true;
          status.textContent = '';
          await navigator.share(shareData);
        } catch (error) {
          if (error?.name !== 'AbortError') showLink();
        }
      });
    }
  }
})();
