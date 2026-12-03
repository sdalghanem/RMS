        const subSelect = document.getElementById("sub-program-select");
      const subDetails = document.getElementById("sub-details");
      const addSelectedBtn = document.getElementById("add-selected");
      const tableBody = document.querySelector("#beneficiaries-table tbody");
      const emptyRow = document.getElementById("empty-row");
      const totalEl = document.getElementById("total-amount");
      const subAfterEl = document.getElementById("sub-after");
      const submitBtn = document.getElementById("submit-btn");
      const uniformAmountInput = document.getElementById("uniform-amount");
      const applyUniformBtn = document.getElementById("apply-uniform");
      const clearUniformBtn = document.getElementById("clear-uniform");

      let subRemaining = 0;
      let sending = false;
      function cents(value) {
        const text = String(value).trim();
        if (!/^\d+(?:\.\d{1,2})?$/.test(text)) return null;
        const [whole, fraction = ""] = text.split(".");
        const valueInCents = Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
        return Number.isSafeInteger(valueInCents) ? valueInCents : null;
      }

      if (applyUniformBtn) {
        applyUniformBtn.addEventListener("click", function () {
          const minor = cents(uniformAmountInput.value);
          uniformAmountInput.setCustomValidity(minor === null || minor <= 0 ? "أدخل مبلغًا موجبًا بحد أقصى منزلتين عشريتين." : "");
          if (!uniformAmountInput.reportValidity()) return;
          const val = minor / 100;

          document.querySelectorAll('input[name="amounts[]"]').forEach(inp => {
            inp.value = val.toFixed(2);
          });

          updateTotals();
        });
      }

      if (clearUniformBtn) {
        clearUniformBtn.addEventListener("click", function () {

          document.querySelectorAll('input[name="amounts[]"]').forEach(inp => {
            inp.value = "";
          });

          if (uniformAmountInput) {
            uniformAmountInput.value = "";
          }

          updateTotals();

        });
      }

      function getSubEl(id) {
        return document.querySelector(`#sub-data .sub-prog[data-id="${id}"]`);
      }
      function renderSubDetails(el) {

        if (!el) {
          subDetails.innerHTML = `
            <div class="alert alert-warning mb-0">
                تعذر العثور على بيانات البرنامج.
            </div>
        `;
          return;
        }

        const balance = Number(el.dataset.balance || 0);

        subRemaining = balance;
        const summaryBalance = document.getElementById("summary-balance");

if (summaryBalance) {
    summaryBalance.innerText =
        balance.toLocaleString("en-US", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        }) + " ر.س";
}
        subDetails.innerHTML = `
        <div class="alert alert-light border mb-0 text-center">

            <div class="text-muted small">
                الرصيد الحالي
            </div>

            <div class="display-6 fw-bold text-success mt-2">
                ${balance.toLocaleString('en-US', {
          minimumFractionDigits: 2,
          maximumFractionDigits: 2
        })} ر.س
            </div>

        </div>
    `;

        updateTotals();
      }
      function updateTotals() {

        let totalCents = 0;
        const inputs = [...tableBody.querySelectorAll('input[name="amounts[]"]')];
        let valid = inputs.length > 0;
        inputs.forEach(inp => {
          const value = cents(inp.value);
          inp.setCustomValidity(value === null || value <= 0 ? "أدخل مبلغًا موجبًا بحد أقصى منزلتين عشريتين." : "");
          valid = valid && value !== null && value > 0;
          totalCents += value || 0;
        });
        valid = valid && Number.isSafeInteger(totalCents);
        const total = totalCents / 100;

        if (totalEl) {
          totalEl.innerText = total.toFixed(2);
        }

        const after = ((cents(String(subRemaining)) || 0) - totalCents) / 100;
        const summaryTotal = document.getElementById("summary-total");
const summaryAfter = document.getElementById("summary-after");

if (summaryTotal) {
    summaryTotal.innerText =
        total.toLocaleString("en-US", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
}

if (summaryAfter) {
    summaryAfter.innerText =
        after.toLocaleString("en-US", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
}
        if (subAfterEl) {
          subAfterEl.innerText = after.toFixed(2) ;

          if (after < 0) {
            subAfterEl.classList.add("text-danger");
          } else {
            subAfterEl.classList.remove("text-danger");
          }
        }

        if (submitBtn) {
          submitBtn.disabled = !(subSelect.value && valid && total > 0 && after >= 0 && !sending);
        }

      }

      subSelect.addEventListener("change", function () {
        const id = this.value;

        if (!id) {
          subDetails.innerHTML = "اختر برنامجًا فرعيًا لعرض الرصيد.";
          subRemaining = 0;
          updateTotals();
          return;
        }

        const el = getSubEl(id);

        if (el) {
          renderSubDetails(el);
        }
      });

      function addBeneficiary(item) {
        const id = String(item.id);
        if ([...tableBody.querySelectorAll('input[name="beneficiary_ids[]"]')].some(input => input.value === id)) return;
        tableBody.querySelector("#empty-row")?.remove();
        const tr = document.createElement("tr");
        tr.dataset.beneficiaryName = item.name;
        tr.innerHTML = `<td><div class="fw-bold"></div><div class="small text-muted"></div><input type="hidden" name="beneficiary_ids[]"></td>
        <td><input type="number" step="0.01" min="0.01" required name="amounts[]" class="form-control amount-input text-center" aria-label="مبلغ الصرف"></td>
        <td><button type="button" class="btn btn-sm btn-outline-danger remove-row" aria-label="حذف المستفيد"><i class="bi bi-trash"></i></button></td>`;
        tr.querySelector(".fw-bold").textContent = item.name;
        tr.querySelector(".small").textContent = item.nn || "—";
        tr.querySelector('[name="beneficiary_ids[]"]').value = id;
        tr.querySelector('[name="amounts[]"]').value = item.amount ?? uniformAmountInput.value;
        tableBody.appendChild(tr);
        document.getElementById("selected-count").innerText = tableBody.querySelectorAll('[name="beneficiary_ids[]"]').length;
      }
      addSelectedBtn.addEventListener("click", function () {
        document.querySelectorAll(".bene-check:checked").forEach(c => {
          const row = c.closest("tr");
          if (c.value && row?.dataset.beneficiaryName) addBeneficiary({id:c.value,name:row.dataset.beneficiaryName,nn:row.dataset.beneficiaryId});
          c.checked = false;
        });
        if (selectAllBene) {selectAllBene.checked = false;selectAllBene.indeterminate = false;}
        updateTotals();
      });

      document.addEventListener("click", function (e) {

        if (e.target.closest(".remove-row")) {

          e.target.closest("tr").remove();
          document.getElementById("selected-count").innerText =
            tableBody.querySelectorAll('input[name="beneficiary_ids[]"]').length;
          
          updateTotals();

          if (!tableBody.querySelectorAll("tr").length) {
            tableBody.innerHTML =
              `<tr id="empty-row">
            <td colspan="3" class="text-center text-muted py-3">
              لم يتم اختيار مستفيدين بعد.
            </td>
          </tr>`;
          }
        }
      });



      document.addEventListener("input", function (e) {

        if (e.target.matches(".amount-input")) {
          updateTotals();
        }

      });

      updateTotals();

      const selectAllBene = document.getElementById("select-all-bene");

     function getVisibleChecks() {

    return Array.from(document.querySelectorAll(".bene-check"))
        .filter(ch => {
            const row = ch.closest("tr");
            return row && row.style.display !== "none";
        });

}

      if (selectAllBene) {

        selectAllBene.addEventListener("change", function () {

          const checks = getVisibleChecks();

          checks.forEach(ch => ch.checked = this.checked);

        });

       document.addEventListener("change", function (e) {

    if (!e.target.classList.contains("bene-check")) return;

    const checks = getVisibleChecks();

    const allChecked = checks.length && checks.every(ch => ch.checked);
    const noneChecked = checks.every(ch => !ch.checked);

    selectAllBene.checked = allChecked;
    selectAllBene.indeterminate = !allChecked && !noneChecked;

});

      }




      // ===============================
// فلترة المستفيدين بدون Reload
// ===============================

const applyFilterBtn = document.getElementById("apply-filter");

if (applyFilterBtn) {

    applyFilterBtn.addEventListener("click", function () {

        const education = document.querySelector('[name="education_level"]').value;
        const gender = document.querySelector('[name="gender"]').value;
        const health = document.querySelector('[name="health_status"]').value;
        const disease = document.querySelector('[name="type_disease"]').value;
        const diseaseQ = document.querySelector('[name="disease_q"]').value.trim().toLowerCase();

const rows = document.querySelectorAll("#beneficiaries-list tbody tr[data-education]");
        rows.forEach(function (row) {

            let show = true;

            if (education && row.dataset.education !== education)
                show = false;

            if (gender && row.dataset.gender !== gender)
                show = false;

            if (health && row.dataset.health !== health)
                show = false;

            if (disease && row.dataset.disease !== disease)
                show = false;

            if (diseaseQ &&
                !row.dataset.diseaseName.toLowerCase().includes(diseaseQ))
                show = false;

            row.style.display = show ? "" : "none";

        });

    });

}

// ===============================
// فلترة المستفيدين مباشرة
// ===============================

function filterBeneficiaries() {

    const educationEl = document.querySelector('[name="education_level"]');
    const genderEl    = document.querySelector('[name="gender"]');
    const healthEl    = document.querySelector('[name="health_status"]');
    const diseaseEl   = document.querySelector('[name="type_disease"]');

    const education = educationEl ? educationEl.value : "";
    const gender    = genderEl ? genderEl.value : "";
    const health    = healthEl ? healthEl.value : "";
    const disease   = diseaseEl ? diseaseEl.value : "";

    document.querySelectorAll("#beneficiaries-list tbody tr").forEach(function(row) {

        if (!row.dataset.education) {
            return;
        }

        let show = true;

        const rowEducation = row.dataset.education || "";
        const rowGender    = row.dataset.gender || "";
        const rowHealth    = row.dataset.health || "";
        const rowDisease   = row.dataset.disease || "";

        // المرحلة الدراسية
        if (education !== "" && rowEducation !== education) {
            show = false;
        }

        // الجنس
        if (gender !== "" && rowGender !== gender) {
            show = false;
        }

        // الحالة الصحية
        if (health !== "" && rowHealth !== health) {
            show = false;
        }

        // نوع المرض
        if (disease !== "" && rowDisease !== disease) {
            show = false;
        }

        row.style.display = show ? "" : "none";
    });
}


// ===============================
// تشغيل الفلاتر مباشرة
// ===============================

[
    "education_level",
    "gender",
    "health_status",
    "type_disease"
].forEach(function(name) {

    const el = document.querySelector(`[name="${name}"]`);

    if (el) {
        el.addEventListener("change", filterBeneficiaries);
    }

});

const stateNode = document.getElementById("disbursement-state");
if (stateNode) {
    const state = JSON.parse(stateNode.textContent);
    subSelect.value = state.sub_program || "";
    document.querySelector('[name="voucher_number"]').value = state.voucher_number || "";
    document.querySelector('[name="notes"]').value = state.notes || "";
    (state.rows || []).forEach(addBeneficiary);
    subSelect.dispatchEvent(new Event("change"));
}
document.getElementById("disbursement-errors")?.focus();
const spendForm = document.getElementById("disbursement-form");
spendForm.addEventListener("submit", event => {
    if (event.defaultPrevented) return; // The shared confirmation dialog has not confirmed yet.
    if (sending) {event.preventDefault();return;}
    sending = true;
    submitBtn.dataset.submitting = "true";
    submitBtn.disabled = true;
    submitBtn.textContent = "جاري التحقق وتنفيذ الصرف…";
    document.getElementById("v2-spend-help")?.replaceChildren(document.createTextNode("إذا انقطع الاتصال، تحقق من رقم السند في آخر أوامر الصرف قبل إعادة المحاولة."));
});

const importForm = document.getElementById("disbursement-import");
let importRows = [];
importForm?.addEventListener("submit", async event => {
    event.preventDefault();
    const status = document.getElementById("import-status");
    const results = document.getElementById("import-results");
    const button = importForm.querySelector("button[type=submit]");
    results.hidden = true; importRows = []; button.disabled = true;
    status.textContent = "جاري قراءة الملف ومطابقة الهويات…";
    try {
        const response = await fetch(importForm.action, {method:"POST",body:new FormData(importForm),credentials:"same-origin"});
        if (!response.headers.get("content-type")?.includes("application/json")) throw new Error("تعذرت المعاينة؛ تحقق من جلسة الدخول والصلاحية.");
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "تعذرت قراءة الملف.");
        importRows = data.rows.filter(row => row.valid);
        const body = results.querySelector("tbody"); body.replaceChildren();
        data.rows.forEach(row => {
            const tr=document.createElement("tr");
            [row.line,row.nn,row.name || "—",row.amount || "يُدخل لاحقًا",row.status].forEach(value => {const td=document.createElement("td");td.textContent=value;tr.appendChild(td);});
            tr.lastChild.className = row.valid ? "text-success" : "text-danger";
            body.appendChild(tr);
        });
        results.hidden = false;
        document.getElementById("import-apply").disabled = !importRows.length;
        status.textContent = `${data.matched} مطابق من ${data.rows.length}. راجع النتائج قبل الإضافة؛ لم تُنفّذ أي عملية صرف.`;
    } catch (error) {status.textContent = error.message || "تعذرت المعاينة؛ حاول مجددًا.";}
    finally {button.disabled = false;}
});
document.getElementById("import-apply")?.addEventListener("click", () => {
    const before = tableBody.querySelectorAll('[name="beneficiary_ids[]"]').length;
    importRows.forEach(row => addBeneficiary({...row,amount:row.amount || uniformAmountInput.value}));
    updateTotals();
    const added = tableBody.querySelectorAll('[name="beneficiary_ids[]"]').length - before;
    document.getElementById("import-status").textContent = `أُضيف ${added} مستفيد؛ تم تجاوز الموجودين بالقائمة. راجع المبالغ ثم نفّذ الصرف من الزر المخصص.`;
});
