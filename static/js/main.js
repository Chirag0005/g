/**
 * static/js/main.js
 * ResumeCraft AI – Dynamic Django Formsets, Gemini AI Integration (Accept/Edit/Reject),
 * and Interactive UI Helpers.
 */

function getCsrfToken() {
    const cookieMatch = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    if (cookieMatch) return decodeURIComponent(cookieMatch[1]);
    const input = document.querySelector('input[name="csrfmiddlewaretoken"]');
    return input ? input.value : '';
}

function togglePasswordInput(inputId, btn) {
    const input = document.getElementById(inputId);
    if (!input) return;
    const isPassword = input.type === 'password';
    input.type = isPassword ? 'text' : 'password';
    const icon = btn.querySelector('i');
    if (icon) {
        icon.className = isPassword ? 'fa-regular fa-eye-slash' : 'fa-regular fa-eye';
    }
}

// ============================================================================
// DYNAMIC DJANGO FORMSET REPEATER ("Add Another Entry")
// ============================================================================
document.addEventListener('DOMContentLoaded', () => {
    const addBtn = document.getElementById('btnAddFormsetEntry');
    const container = document.getElementById('formsetEntriesContainer');
    const emptyTemplate = document.getElementById('emptyFormsetTemplate');
    const totalFormsInput = document.querySelector('input[name$="-TOTAL_FORMS"]');

    if (addBtn && container && emptyTemplate && totalFormsInput) {
        addBtn.addEventListener('click', () => {
            const currentCount = parseInt(totalFormsInput.value, 10) || 0;
            const html = emptyTemplate.innerHTML.replace(/__prefix__/g, currentCount);
            const wrapper = document.createElement('div');
            wrapper.innerHTML = html.trim();
            const newNode = wrapper.firstElementChild;
            if (newNode) {
                container.appendChild(newNode);
                totalFormsInput.value = currentCount + 1;
                wireExperienceCheckboxes(newNode);
            }
        });
    }

    wireExperienceCheckboxes(document);

    // Template option click highlight in Step 9 + immediate live preview switch
    document.querySelectorAll('.template-option-card').forEach((card) => {
        card.addEventListener('click', () => {
            document.querySelectorAll('.template-option-card').forEach(c => c.classList.remove('selected'));
            card.classList.add('selected');
            const radio = card.querySelector('input[type="radio"]');
            if (radio) {
                radio.checked = true;
                refreshLivePreviewNow();
            }
        });
    });

    // Real-time live preview & autosave for Wizard Steps 1-9
    initWizardLivePreview();
});

let livePreviewTimer = null;
let wizardFormDirty = false;
let isWizardSubmitting = false;

function initWizardLivePreview() {
    const wizardForm = document.getElementById('wizardStepForm');
    if (!wizardForm) return;

    const markDirtyAndSync = () => {
        wizardFormDirty = true;
        const statusEl = document.getElementById('liveSaveStatus');
        if (statusEl) {
            statusEl.innerHTML = '<span class="spinner-border spinner-border-sm text-primary me-1" style="width:12px;height:12px;"></span> Updating preview...';
        }
        clearTimeout(livePreviewTimer);
        livePreviewTimer = setTimeout(() => {
            refreshLivePreviewNow();
        }, 350);
    };

    wizardForm.addEventListener('input', markDirtyAndSync);
    wizardForm.addEventListener('change', markDirtyAndSync);

    wizardForm.addEventListener('submit', (e) => {
        if (isWizardSubmitting) {
            e.preventDefault();
            return;
        }
        isWizardSubmitting = true;
        wizardFormDirty = false;
    });

    // Save automatically before navigating when clicking top stepper links
    document.querySelectorAll('a[data-wizard-step]').forEach((link) => {
        link.addEventListener('click', (e) => {
            if (!wizardFormDirty || isWizardSubmitting) return;
            const targetStep = link.getAttribute('data-wizard-step');
            const nextInput = wizardForm.querySelector('input[name="next_step"]');
            if (targetStep && nextInput) {
                e.preventDefault();
                isWizardSubmitting = true;
                wizardFormDirty = false;
                nextInput.value = targetStep;
                wizardForm.submit();
            }
        });
    });
}

window.refreshLivePreviewNow = async function() {
    const wizardForm = document.getElementById('wizardStepForm');
    const iframe = document.getElementById('livePreviewIframe');
    const statusEl = document.getElementById('liveSaveStatus');
    const tmplLabel = document.getElementById('liveTemplateLabel');
    if (!wizardForm || !iframe) return;

    const syncUrl = wizardForm.getAttribute('data-live-sync-url');
    if (!syncUrl) return;

    try {
        const formData = new FormData(wizardForm);
        const resp = await fetch(syncUrl, {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCsrfToken(),
            },
            body: formData,
        });
        if (!resp.ok) return;
        const data = await resp.json();
        if (data.success && data.html) {
            iframe.srcdoc = data.html;
            if (tmplLabel && data.template_label) {
                tmplLabel.textContent = data.template_label;
            }
            if (statusEl) {
                if (data.saved) {
                    wizardFormDirty = false;
                    statusEl.innerHTML = '<i class="fa-solid fa-circle-check text-success me-1"></i> Saved to database';
                } else {
                    statusEl.innerHTML = '<i class="fa-solid fa-eye text-primary me-1"></i> Live Preview (Click Save & Next to store)';
                }
            }
        }
    } catch (e) {
        if (statusEl) {
            statusEl.innerHTML = '<i class="fa-solid fa-triangle-exclamation text-warning me-1"></i> Sync pending';
        }
    }
};

function wireExperienceCheckboxes(root) {
    root.querySelectorAll('input[name$="-currently_working"]').forEach((chk) => {
        const card = chk.closest('.formset-entry-card');
        if (!card) return;
        const endDateInput = card.querySelector('input[name$="-end_date"]');
        const sync = () => {
            if (!endDateInput) return;
            if (chk.checked) {
                endDateInput.value = 'Present';
                endDateInput.readOnly = true;
            } else {
                if (endDateInput.value === 'Present') endDateInput.value = '';
                endDateInput.readOnly = false;
            }
        };
        chk.addEventListener('change', sync);
        sync();
    });
}

// ============================================================================
// GOOGLE GEMINI AI HELPERS (Never overwrite without user review/accept)
// ============================================================================
async function postAiRequest(url, payload) {
    const resp = await fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCsrfToken(),
        },
        body: JSON.stringify(payload),
    });
    const data = await resp.json();
    if (!resp.ok && !data.error) {
        throw new Error(`HTTP ${resp.status}`);
    }
    return data;
}

// FEATURE 1: Professional Summary Generator (Step 2)
window.generateSummaryWithAi = async function(resumeId) {
    const roleInput = document.getElementById('aiSummaryTargetRole');
    const resultBox = document.getElementById('aiSummaryResultBox');
    const suggestionTextarea = document.getElementById('aiSummarySuggestionText');
    const errBox = document.getElementById('aiSummaryErrorBox');
    const btn = document.getElementById('btnAiGenerateSummary');

    if (errBox) errBox.classList.add('d-none');
    if (resultBox) resultBox.classList.add('d-none');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Generating...';
    }

    try {
        const res = await postAiRequest('/ai/summary/', {
            resume_id: resumeId,
            target_role: roleInput ? roleInput.value : '',
        });
        if (res.success && res.suggestion) {
            suggestionTextarea.value = res.suggestion;
            resultBox.classList.remove('d-none');
        } else {
            errBox.textContent = res.error || 'Could not generate summary.';
            errBox.classList.remove('d-none');
        }
    } catch (e) {
        errBox.textContent = 'Network or server error while contacting Gemini AI.';
        errBox.classList.remove('d-none');
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles me-1"></i> Generate with AI';
        }
    }
};

window.acceptAiSummary = function() {
    const suggestion = document.getElementById('aiSummarySuggestionText');
    const targetField = document.getElementById('id_professional_summary');
    if (suggestion && targetField) {
        targetField.value = suggestion.value.trim();
        document.getElementById('aiSummaryResultBox').classList.add('d-none');
        wizardFormDirty = true;
        refreshLivePreviewNow();
    }
};

window.rejectAiBox = function(boxId) {
    const el = document.getElementById(boxId);
    if (el) el.classList.add('d-none');
};

// FEATURE 2: Project Description Improver (Step 5)
window.improveProjectCardWithAi = async function(btn) {
    const card = btn.closest('.formset-entry-card');
    if (!card) return;
    const nameEl = card.querySelector('input[name$="-name"]');
    const techEl = card.querySelector('input[name$="-technologies"]');
    const descEl = card.querySelector('textarea[name$="-description"]');
    const box = card.querySelector('.ai-inline-suggestion');
    const sugText = card.querySelector('.ai-inline-textarea');
    const errEl = card.querySelector('.ai-inline-error');

    errEl.classList.add('d-none');
    box.classList.add('d-none');
    btn.disabled = true;
    const origHtml = btn.innerHTML;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Improving...';

    try {
        const res = await postAiRequest('/ai/improve-project/', {
            name: nameEl ? nameEl.value : '',
            technologies: techEl ? techEl.value : '',
            description: descEl ? descEl.value : '',
        });
        if (res.success && res.suggestion) {
            sugText.value = res.suggestion;
            box.classList.remove('d-none');
        } else {
            errEl.textContent = res.error || 'Unable to improve project description.';
            errEl.classList.remove('d-none');
        }
    } catch (e) {
        errEl.textContent = 'Error contacting Gemini AI service.';
        errEl.classList.remove('d-none');
    } finally {
        btn.disabled = false;
        btn.innerHTML = origHtml;
    }
};

window.acceptInlineSuggestion = function(btn, targetSelector) {
    const card = btn.closest('.formset-entry-card');
    const sugText = card.querySelector('.ai-inline-textarea');
    const targetField = card.querySelector(targetSelector);
    if (sugText && targetField) {
        targetField.value = sugText.value.trim();
        card.querySelector('.ai-inline-suggestion').classList.add('d-none');
        wizardFormDirty = true;
        refreshLivePreviewNow();
    }
};

// FEATURE 3: Experience Description Improver (Step 4)
window.improveExperienceCardWithAi = async function(btn) {
    const card = btn.closest('.formset-entry-card');
    if (!card) return;
    const titleEl = card.querySelector('input[name$="-job_title"]');
    const companyEl = card.querySelector('input[name$="-company"]');
    const respEl = card.querySelector('textarea[name$="-responsibilities"]');
    const achEl = card.querySelector('textarea[name$="-achievements"]');
    const box = card.querySelector('.ai-inline-suggestion');
    const sugText = card.querySelector('.ai-inline-textarea');
    const errEl = card.querySelector('.ai-inline-error');

    errEl.classList.add('d-none');
    box.classList.add('d-none');
    btn.disabled = true;
    const origHtml = btn.innerHTML;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Improving...';

    try {
        const res = await postAiRequest('/ai/improve-experience/', {
            job_title: titleEl ? titleEl.value : '',
            company: companyEl ? companyEl.value : '',
            responsibilities: respEl ? respEl.value : '',
            achievements: achEl ? achEl.value : '',
        });
        if (res.success && res.suggestion) {
            sugText.value = res.suggestion;
            box.classList.remove('d-none');
        } else {
            errEl.textContent = res.error || 'Unable to improve responsibilities.';
            errEl.classList.remove('d-none');
        }
    } catch (e) {
        errEl.textContent = 'Error contacting Gemini AI service.';
        errEl.classList.remove('d-none');
    } finally {
        btn.disabled = false;
        btn.innerHTML = origHtml;
    }
};

// FEATURE 4: Skills Suggestions (Step 6)
window.suggestSkillsWithAi = async function(resumeId) {
    const roleInput = document.getElementById('aiSkillTargetRole');
    const outBox = document.getElementById('aiSkillsResultBox');
    const errBox = document.getElementById('aiSkillsErrorBox');
    const btn = document.getElementById('btnAiSuggestSkills');

    errBox.classList.add('d-none');
    outBox.innerHTML = '';
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Analyzing Role...';

    try {
        const res = await postAiRequest('/ai/suggest-skills/', {
            resume_id: resumeId,
            target_role: roleInput ? roleInput.value : '',
        });
        if (res.success && res.data) {
            let html = '<div class="small fw-semibold text-muted mb-2">Click any suggested skill to add it to your form:</div>';
            for (const [cat, skills] of Object.entries(res.data)) {
                if (!Array.isArray(skills) || skills.length === 0) continue;
                html += `<div class="mb-2"><span class="small fw-bold text-dark me-2">${escapeHtml(cat)}:</span>`;
                skills.forEach((sk) => {
                    html += `<button type="button" class="skill-chip-btn" onclick="addSuggestedSkillRow('${escapeJs(cat)}', '${escapeJs(sk)}', this)">+ ${escapeHtml(sk)}</button>`;
                });
                html += '</div>';
            }
            outBox.innerHTML = html;
            outBox.classList.remove('d-none');
        } else {
            errBox.textContent = res.error || 'Could not generate skill suggestions.';
            errBox.classList.remove('d-none');
        }
    } catch (e) {
        errBox.textContent = 'Error contacting Gemini AI service.';
        errBox.classList.remove('d-none');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="fa-solid fa-sparkles me-1"></i> Suggest Skills';
    }
};

window.addSuggestedSkillRow = function(categoryLabel, skillName, chipBtn) {
    const container = document.getElementById('formsetEntriesContainer');
    const addBtn = document.getElementById('btnAddFormsetEntry');
    if (!container || !addBtn) return;

    // Look for an empty existing row first
    let targetCard = null;
    for (const card of container.querySelectorAll('.formset-entry-card')) {
        const nameInput = card.querySelector('input[name$="-name"]');
        if (nameInput && !nameInput.value.trim()) {
            targetCard = card;
            break;
        }
    }
    if (!targetCard) {
        addBtn.click();
        const cards = container.querySelectorAll('.formset-entry-card');
        targetCard = cards[cards.length - 1];
    }

    if (targetCard) {
        const catSelect = targetCard.querySelector('select[name$="-category"]');
        const nameInput = targetCard.querySelector('input[name$="-name"]');
        if (catSelect) {
            for (const opt of catSelect.options) {
                if (opt.value.toLowerCase() === categoryLabel.toLowerCase()) {
                    catSelect.value = opt.value;
                    break;
                }
            }
        }
        if (nameInput) {
            nameInput.value = skillName;
            wizardFormDirty = true;
            refreshLivePreviewNow();
        }
        if (chipBtn) {
            chipBtn.disabled = true;
            chipBtn.innerHTML = `<i class="fa-solid fa-check"></i> ${escapeHtml(skillName)}`;
        }
    }
};

// FEATURE 5: ATS Resume Analyzer (Step 10 / Preview)
window.runAtsAnalysis = async function(resumeId) {
    const outBox = document.getElementById('aiAtsOutput');
    const btn = document.getElementById('btnRunAts');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Scanning Resume...';
    outBox.innerHTML = '';

    try {
        const res = await postAiRequest('/ai/ats-analyze/', { resume_id: resumeId });
        if (!res.success) {
            outBox.innerHTML = `<div class="alert alert-warning small mb-0">${escapeHtml(res.error)}</div>`;
            return;
        }
        const d = res.data || {};
        let html = '<div class="border rounded-3 p-3 bg-white mt-2">';
        if (d.ats_score !== null && d.ats_score !== undefined) {
            html += `<div class="d-flex justify-content-between align-items-center mb-2">
                <span class="fw-bold">Indicative ATS Score</span>
                <span class="badge bg-primary fs-6">${escapeHtml(String(d.ats_score))}/100</span>
            </div>`;
        }
        html += renderBulletList('Missing Sections', d.missing_sections, 'text-danger');
        html += renderBulletList('Weak Descriptions', d.weak_descriptions, 'text-warning');
        html += renderBulletList('Formatting Suggestions', d.formatting_suggestions, 'text-info');
        html += renderBulletList('Recommended Keywords', d.keyword_suggestions, 'text-primary');
        html += renderBulletList('General Recommendations', d.recommendations, 'text-success');
        html += '</div>';
        outBox.innerHTML = html;
    } catch (e) {
        outBox.innerHTML = '<div class="alert alert-danger small mb-0">Failed to run ATS scan.</div>';
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="fa-solid fa-gauge-high me-1"></i> Analyze ATS Score';
    }
};

// FEATURE 6: Job Description Matching (Step 10 / Preview)
window.runJobMatch = async function(resumeId) {
    const jdEl = document.getElementById('aiJobDescriptionInput');
    const outBox = document.getElementById('aiJobMatchOutput');
    const btn = document.getElementById('btnRunJobMatch');

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Matching...';
    outBox.innerHTML = '';

    try {
        const res = await postAiRequest('/ai/job-match/', {
            resume_id: resumeId,
            job_description: jdEl ? jdEl.value : '',
        });
        if (!res.success) {
            outBox.innerHTML = `<div class="alert alert-warning small mb-0">${escapeHtml(res.error)}</div>`;
            return;
        }
        const d = res.data || {};
        let html = '<div class="border rounded-3 p-3 bg-white mt-2">';
        if (d.match_percentage !== null && d.match_percentage !== undefined) {
            html += `<div class="d-flex justify-content-between align-items-center mb-2">
                <span class="fw-bold">Job Alignment</span>
                <span class="badge bg-success fs-6">${escapeHtml(String(d.match_percentage))}%</span>
            </div>`;
        }
        html += renderBulletList('Matching Skills', d.matching_skills, 'text-success');
        html += renderBulletList('Missing Skills', d.missing_skills, 'text-danger');
        html += renderBulletList('Relevant Keywords', d.relevant_keywords, 'text-primary');
        html += renderBulletList('Areas to Improve', d.areas_requiring_improvement, 'text-warning');
        html += renderBulletList('Tailoring Suggestions', d.tailoring_suggestions, 'text-dark');
        html += '</div>';
        outBox.innerHTML = html;
    } catch (e) {
        outBox.innerHTML = '<div class="alert alert-danger small mb-0">Failed to compare job description.</div>';
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="fa-solid fa-bullseye me-1"></i> Match Job Description';
    }
};

function renderBulletList(heading, items, colorClass) {
    if (!Array.isArray(items) || items.length === 0) return '';
    let html = `<div class="mb-2"><div class="small fw-bold ${colorClass}">${escapeHtml(heading)}</div><ul class="small mb-0 ps-3">`;
    items.forEach((it) => {
        html += `<li>${escapeHtml(String(it))}</li>`;
    });
    html += '</ul></div>';
    return html;
}

function escapeHtml(str) {
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

function escapeJs(str) {
    return String(str).replace(/\\/g, '\\\\').replace(/'/g, "\\'");
}
