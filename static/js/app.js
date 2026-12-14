/**
 * Global UI Controller — Sidebar toggle, Confirm Modal, Scroll Reveal, Loading States
 */
document.addEventListener('DOMContentLoaded', () => {
  // 1. Mobile sidebar toggle
  const sidebar = document.getElementById('app-sidebar');
  const menuBtn = document.getElementById('mobile-menu-btn');
  if (sidebar && menuBtn) {
    menuBtn.addEventListener('click', () => sidebar.classList.toggle('is-open'));
    document.addEventListener('click', (e) => {
      if (
        window.innerWidth <= 960 &&
        sidebar.classList.contains('is-open') &&
        !sidebar.contains(e.target) &&
        !menuBtn.contains(e.target)
      ) {
        sidebar.classList.remove('is-open');
      }
    });
  }

  // 2. Subtle staggered reveal animations via IntersectionObserver
  const reveals = document.querySelectorAll('.reveal, .stats-grid .stat-card');
  reveals.forEach((el, idx) => {
    el.classList.add('reveal');
    el.style.transitionDelay = `${Math.min(idx * 45, 270)}ms`;
  });
  if ('IntersectionObserver' in window && reveals.length) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-visible');
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.05 }
    );
    reveals.forEach((el) => observer.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add('is-visible'));
  }

  // 3. Confirmation modal for sensitive actions
  const modal = document.getElementById('confirm-modal');
  const modalTitle = document.getElementById('confirm-modal-title');
  const modalBody = document.getElementById('confirm-modal-body');
  const modalReasonWrap = document.getElementById('confirm-modal-reason-wrap');
  const modalReasonInput = document.getElementById('confirm-modal-reason');
  const modalForm = document.getElementById('confirm-modal-form');
  const modalCancel = document.getElementById('confirm-modal-cancel');

  if (modal && modalForm) {
    document.querySelectorAll('[data-confirm-action]').forEach((btn) => {
      btn.addEventListener('click', (e) => {
        e.preventDefault();
        modalForm.action = btn.dataset.confirmAction;
        modalTitle.textContent = btn.dataset.confirmTitle || 'تأكيد العملية';
        modalBody.textContent = btn.dataset.confirmMessage || 'هل أنت متأكد من تنفيذ هذا الإجراء؟';
        const needsReason = btn.dataset.requireReason === 'true';
        if (modalReasonWrap && modalReasonInput) {
          modalReasonWrap.style.display = needsReason ? 'flex' : 'none';
          modalReasonInput.required = needsReason;
          modalReasonInput.value = '';
        }
        modal.classList.add('is-open');
      });
    });

    if (modalCancel) {
      modalCancel.addEventListener('click', () => modal.classList.remove('is-open'));
    }
    modal.addEventListener('click', (e) => {
      if (e.target === modal) modal.classList.remove('is-open');
    });
  }

  // 4. Form submit loading feedback
  document.querySelectorAll('form[data-loading-submit]').forEach((form) => {
    form.addEventListener('submit', () => {
      const btn = form.querySelector('button[type="submit"]');
      if (btn) {
        btn.classList.add('is-loading');
        btn.disabled = true;
      }
    });
  });
});

