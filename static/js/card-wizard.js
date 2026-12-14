/**
 * 8-Step Card Issuance Wizard with live server-side CardRenderService previews.
 * Preview NEVER issues or persists the card until step 8 confirmation submit.
 */
document.addEventListener('DOMContentLoaded', () => {
  const wizardEl = document.getElementById('card-wizard');
  if (!wizardEl) return;

  const totalSteps = 8;
  let currentStep = 1;

  const panels = wizardEl.querySelectorAll('[data-step-panel]');
  const pills = wizardEl.querySelectorAll('[data-step-pill]');
  const prevBtn = document.getElementById('wizard-prev');
  const nextBtn = document.getElementById('wizard-next');
  const submitActions = document.getElementById('wizard-submit-actions');

  const holderSelect = document.getElementById('id_holder');
  const holderSearch = document.getElementById('holder-quick-search');
  const cardTypeSelect = document.getElementById('id_card_type');
  const issueDateInput = document.getElementById('id_issue_date');
  const expiryDateInput = document.getElementById('id_expiry_date');
  const classCheckboxes = wizardEl.querySelectorAll('input[name="accreditation_classes"]');

  const frontImg = document.getElementById('live-front-preview');
  const backImg = document.getElementById('live-back-preview');
  const previewStatus = document.getElementById('preview-loading-status');
  const previewEndpoint = wizardEl.dataset.previewUrl;
  const serialPreview = wizardEl.dataset.serialPreview;
  const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;

  const holdersData = JSON.parse(document.getElementById('holders-data-json').textContent || '[]');
  const holdersMap = new Map(holdersData.map((h) => [String(h.id), h]));

  function selectedClassIds() {
    return Array.from(classCheckboxes).filter((cb) => cb.checked).map((cb) => cb.value);
  }

  function updateSummary() {
    const h = holdersMap.get(String(holderSelect.value));
    document.getElementById('summary-holder-ar').textContent = h ? h.name_ar : '—';
    document.getElementById('summary-holder-en').textContent = h ? h.name_en : '—';
    document.getElementById('summary-holder-id').textContent = h ? h.national_id : '—';
    document.getElementById('summary-card-type').textContent =
      cardTypeSelect.options[cardTypeSelect.selectedIndex]?.text || '—';
    document.getElementById('summary-issue-date').textContent = issueDateInput.value || '—';
    document.getElementById('summary-expiry-date').textContent = expiryDateInput.value || '—';

    const labels = Array.from(classCheckboxes)
      .filter((cb) => cb.checked)
      .map((cb) => cb.closest('label')?.dataset.code || cb.value);
    document.getElementById('summary-classes').textContent = labels.length ? labels.join(', ') : 'لم يتم اختيار فئات';

    const holderCard = document.getElementById('selected-holder-card');
    if (holderCard) {
      if (h) {
        holderCard.innerHTML = `
          <div style="display:flex;align-items:center;gap:12px;">
            ${h.photo_url ? `<img src="${h.photo_url}" class="avatar-thumb" alt="">` : ''}
            <div>
              <div style="font-weight:600;">${h.name_ar}</div>
              <div class="text-xs text-muted ltr">${h.name_en} · <span class="mono">${h.national_id}</span></div>
            </div>
          </div>`;
      } else {
        holderCard.innerHTML = '<span class="text-sm text-muted">يرجى اختيار حامل بطاقة من القائمة.</span>';
      }
    }
  }

  let previewTimer = null;
  async function refreshPreview() {
    if (!holderSelect.value || !previewEndpoint) return;
    if (previewStatus) previewStatus.textContent = 'جاري تحديث المعاينة...';
    try {
      const resp = await fetch(previewEndpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        body: JSON.stringify({
          holder_id: holderSelect.value,
          class_ids: selectedClassIds(),
          issue_date: issueDateInput.value,
          expiry_date: expiryDateInput.value,
          serial_preview: serialPreview,
        }),
      });
      if (!resp.ok) throw new Error('Preview failed');
      const data = await resp.json();
      if (frontImg && data.front) frontImg.src = data.front;
      if (backImg && data.back) backImg.src = data.back;
      if (previewStatus) previewStatus.textContent = 'تم تحديث المعاينة الحية (لم يتم الإصدار بعد)';
    } catch (_) {
      if (previewStatus) previewStatus.textContent = 'تعذر تحميل المعاينة، تحقق من اختيار حامل البطاقة.';
    }
  }

  function schedulePreview() {
    clearTimeout(previewTimer);
    previewTimer = setTimeout(refreshPreview, 250);
  }

  function validateStep(step) {
    if (step === 1 && !holderSelect.value) {
      alert('يرجى اختيار حامل البطاقة للمتابعة.');
      return false;
    }
    if (step === 3 && selectedClassIds().length === 0) {
      alert('يرجى اختيار فئة اعتماد واحدة على الأقل.');
      return false;
    }
    if (step === 4 && (!issueDateInput.value || !expiryDateInput.value || expiryDateInput.value <= issueDateInput.value)) {
      alert('يرجى تحديد تاريخ إصدار وانتهاء صحيحين.');
      return false;
    }
    return true;
  }

  function goToStep(step) {
    currentStep = Math.max(1, Math.min(totalSteps, step));
    panels.forEach((p) => {
      p.style.display = Number(p.dataset.stepPanel) === currentStep ? 'block' : 'none';
    });
    pills.forEach((pill) => {
      const s = Number(pill.dataset.stepPill);
      pill.classList.toggle('is-active', s === currentStep);
      pill.classList.toggle('is-done', s < currentStep);
    });
    prevBtn.style.visibility = currentStep === 1 ? 'hidden' : 'visible';
    nextBtn.style.display = currentStep === totalSteps ? 'none' : 'inline-flex';
    submitActions.style.display = currentStep === totalSteps ? 'flex' : 'none';

    updateSummary();
    if (currentStep === 5 || currentStep === 6) {
      refreshPreview();
    }
  }

  if (holderSearch && holderSelect) {
    holderSearch.addEventListener('input', () => {
      const q = holderSearch.value.trim().toLowerCase();
      Array.from(holderSelect.options).forEach((opt) => {
        if (!opt.value) return;
        const h = holdersMap.get(opt.value);
        const text = h ? `${h.name_ar} ${h.name_en} ${h.national_id}`.toLowerCase() : opt.text.toLowerCase();
        opt.hidden = q && !text.includes(q);
      });
    });
  }

  [holderSelect, cardTypeSelect, issueDateInput, expiryDateInput].forEach((el) => {
    if (el) el.addEventListener('change', () => { updateSummary(); schedulePreview(); });
  });
  classCheckboxes.forEach((cb) => cb.addEventListener('change', () => { updateSummary(); schedulePreview(); }));

  prevBtn.addEventListener('click', () => goToStep(currentStep - 1));
  nextBtn.addEventListener('click', () => {
    if (validateStep(currentStep)) goToStep(currentStep + 1);
  });
  pills.forEach((pill) => {
    pill.addEventListener('click', () => {
      const target = Number(pill.dataset.stepPill);
      if (target < currentStep || validateStep(currentStep)) goToStep(target);
    });
  });

  goToStep(1);
});

