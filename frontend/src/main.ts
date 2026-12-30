
/// <reference types="vite/client" />
import "@fortawesome/fontawesome-free/css/all.min.css";
import "./style.css";
const API = "/api";

type MonthlyPlan = {
  month: number;
  target: number;
  achievement_rate: number;
  forecast?: number;
  weekly_shares: number[];
  is_locked?: boolean;
};

type Gateway = {
  id: number;
  name: string;
  share_percent: number;
  settlement_days: number;
  fee_percent: number;
};

type AnnualGatewayShare = {
  gateway_id: number;
  name: string;
  share_percent: number;
  is_custom: boolean;
};

type AnnualGatewayWeek = {
  week_number: number;
  week_start_date: string;
  week_end_date: string;
  gateways: AnnualGatewayShare[];
};

type AnnualGatewaySharesResponse = {
  year: number;
  month: number;
  weeks: AnnualGatewayWeek[];
};

type GatewayCashIn = {
  gateway_id: number;
  name: string;
  expected_cash_in: number;
  actual_cash_in: number | null;
  cash_in_variance: number | null;
};

type Week = {
  week_number: number;
  start_date: string;
  end_date: string;
  start_date_jalali: string;
  end_date_jalali: string;
  forecast_sales: number;
  expected_cash_in: number;
  gateway_cash_ins: GatewayCashIn[];
  actual_cash_in: number;
  cash_in_variance: number;
};

const monthNames = [
  "فروردین", "اردیبهشت", "خرداد", "تیر",
  "مرداد", "شهریور", "مهر", "آبان",
  "آذر", "دی", "بهمن", "اسفند"
];

const defaultShares = [30, 25, 20, 25];

let selectedYear = 1405;
let selectedMonth = 1;

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {})
    }
  });

  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `HTTP ${response.status}`);
  }

  return response.json() as Promise<T>;
}

type AuthUser = {
  id: number;
  username: string;
  role: "admin" | "user";
  is_active: boolean;
};

let currentUser: AuthUser | null = null;

function renderLogin(): void {
  const app = document.querySelector<HTMLDivElement>("#app");
  if (!app) return;

  app.innerHTML = `
    <div class="auth-screen">
      <form id="login-form" class="auth-card">
        <h2>ورود به سامانه</h2>
        <p>سامانه مدیریت جریان نقدی</p>

        <label for="login-username">نام کاربری</label>
        <input class="form-control" id="login-username" name="username"
               type="text" required autocomplete="username" />

        <label for="login-password">رمز عبور</label>
        <input class="form-control" id="login-password" name="password"
               type="password" required autocomplete="current-password" />

        <button type="submit">ورود</button>
        <p id="login-error"></p>
      </form>
    </div>
  `;

  document.querySelector<HTMLFormElement>("#login-form")
    ?.addEventListener("submit", async event => {
      event.preventDefault();

      const username = document.querySelector<HTMLInputElement>(
        "#login-username"
      )?.value.trim();

      const password = document.querySelector<HTMLInputElement>(
        "#login-password"
      )?.value;

      const errorElement = document.querySelector<HTMLElement>(
        "#login-error"
      );

      try {
        await request("/auth/login", {
          method: "POST",
          body: JSON.stringify({ username, password })
        });

        currentUser = await request<AuthUser>("/auth/me");

        renderLayout();
        loadAnnualPlan();
      } catch {
        if (errorElement) {
          errorElement.textContent = "نام کاربری یا رمز عبور صحیح نیست.";
        }
      }
    });
}

async function initializeAuth(): Promise<void> {
  try {
    currentUser = await request<AuthUser>("/auth/me");

    if (!currentUser.is_active) {
      currentUser = null;
      renderLogin();
      return;
    }

    renderLayout();
    loadAnnualPlan();
  } catch {
    currentUser = null;
    renderLogin();
  }
}
function money(value: number): string {
  return new Intl.NumberFormat("fa-IR", {
    maximumFractionDigits: 0
  }).format(value);
}

function numberInput(
  value: number,
  min = 0,
  step = 1
): string {
  return `<input class="form-control" type="number" min="${min}" step="${step}" value="${value}" />`;
}

function renderLayout(): void {
  const app = document.querySelector<HTMLDivElement>("#app");
  if (!app) return;

  app.innerHTML = `
    <div class="app-shell">
      <aside class="sidebar">
        <div class="sidebar-brand">
          <div class="brand-icon">ج</div>
          <div class="brand-text">
            <strong>مدیریت مالی</strong>
            <small>سامانه جریان نقدی</small>
          </div>
        </div>

        <div class="sidebar-section-title">منوی اصلی</div>

        <nav class="sidebar-nav">
          <button data-tab="annual" class="sidebar-link active" title="برنامه سالانه">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <rect x="3" y="3" width="7" height="7" rx="1.5"/>
              <rect x="14" y="3" width="7" height="7" rx="1.5"/>
              <rect x="3" y="14" width="7" height="7" rx="1.5"/>
              <rect x="14" y="14" width="7" height="7" rx="1.5"/>
            </svg>
            <span>برنامه سالانه</span>
          </button>

          <button data-tab="cashflow" class="sidebar-link" title="جریان نقدی">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M3 17l6-6 4 4 8-9"/>
              <path d="M15 6h6v6"/>
            </svg>
            <span>جریان نقدی</span>
          </button>

          <button data-tab="gateways" class="sidebar-link" title="درگاه‌های پرداخت">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <rect x="2.5" y="5" width="19" height="14" rx="2"/>
              <path d="M3 10h18M7 15h4"/>
            </svg>
            <span>درگاه‌های پرداخت</span>
          </button>

          <button data-tab="marketing" class="sidebar-link" title="بودجه تبلیغات">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M3 10v4h4l10 5V5L7 10H3z"/>
              <path d="M7 14l2 6h4l-3-5M20 9l2-2M20 15l2 2"/>
            </svg>
            <span>بودجه تبلیغات</span>
          </button>
        </nav>

        <div class="sidebar-bottom">
          <div class="sidebar-user">
            <div class="user-avatar">
              ${(currentUser?.username ?? "U").slice(0, 1).toUpperCase()}
            </div>
            <div class="user-details">
              <strong>${currentUser?.username ?? ""}</strong>
              <small>${currentUser?.role === "admin" ? "مدیر سیستم" : "کاربر"}</small>
            </div>
          </div>

          <button id="logout-button" class="sidebar-logout" type="button" title="خروج از حساب">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M10 17l5-5-5-5M15 12H3"/>
              <path d="M12 3h7a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-7"/>
            </svg>
            <span>خروج از حساب</span>
          </button>
        </div>
      </aside>

      <div class="workspace">
        <header class="topbar">
          <div class="page-heading">
            <h1>مدیریت جریان نقدی</h1>
            <p>سامانه مدیریت جریان نقدی</p>
          </div>

          <div class="period">
            <label for="year">سال شمسی</label>
            <input class="form-control" id="year" type="number" value="${selectedYear}" />
            <label for="month">ماه</label>
            <select class="form-control" id="month">
              ${monthNames.map((name, index) =>
                `<option value="${index + 1}"
                  ${index + 1 === selectedMonth ? "selected" : ""}>
                  ${name}
                </option>`
              ).join("")}
            </select>
          </div>
        </header>

        <main class="workspace-content">
          <section id="annual" class="panel"></section>
          <section id="cashflow" class="panel hidden"></section>
          <section id="gateways" class="panel hidden"></section>
          <section id="marketing" class="panel hidden"></section>
        </main>
      </div>
    </div>

    <div id="message" class="message"></div>
  `;

  document.querySelector<HTMLButtonElement>("#logout-button")
    ?.addEventListener("click", async () => {
      try {
        await request("/auth/logout", { method: "POST" });
        currentUser = null;
        renderLogin();
      } catch (error) {
        showMessage(String(error), true);
      }
    });

  document.querySelectorAll<HTMLButtonElement>("[data-tab]")
    .forEach(button => {
      button.addEventListener("click", () => {
        showTab(button.dataset.tab || "annual");
      });
    });

  document.querySelector<HTMLInputElement>("#year")
    ?.addEventListener("change", event => {
      selectedYear = Number(
        (event.target as HTMLInputElement).value
      );
      refreshCurrentTab();
    });

  document.querySelector<HTMLSelectElement>("#month")
    ?.addEventListener("change", event => {
      selectedMonth = Number(
        (event.target as HTMLSelectElement).value
      );
      refreshCurrentTab();
    });
}

function showMessage(message: string, error = false): void {
  const element = document.querySelector<HTMLDivElement>("#message");
  if (!element) return;

  element.textContent = message;
  element.className = error
    ? "message error"
    : "message success";
}

function showTab(tab: string): void {
  document.querySelectorAll(".panel").forEach(panel => {
    panel.classList.add("hidden");
  });

  document.querySelector(`#${tab}`)?.classList.remove("hidden");

  document.querySelectorAll("[data-tab]").forEach(button => {
    button.classList.remove("active");
  });

  document.querySelector(`[data-tab="${tab}"]`)
    ?.classList.add("active");

  refreshCurrentTab();
}

function refreshCurrentTab(): void {
  const active = document.querySelector<HTMLButtonElement>(
    "[data-tab].active"
  );

  const tab = active?.dataset.tab || "annual";

  if (tab === "annual") loadAnnualPlan();
  if (tab === "cashflow") loadCashflow();
  if (tab === "gateways") loadGateways();
  if (tab === "marketing") loadMarketing();
}

// ---------------- Annual Plan ----------------

async function loadAnnualPlan(): Promise<void> {
  const panel = document.querySelector<HTMLDivElement>("#annual");
  if (!panel) return;

  try {
    const data = await request<{
      year: number;
      months: MonthlyPlan[];
    }>(`/annual-plan/${selectedYear}`);

    const map = new Map(
      data.months.map(item => [item.month, item])
    );

    const isAdmin = currentUser?.role === "admin";

    panel.innerHTML = `
      <div class="section-heading">
        <h2>برنامه سالانه فروش</h2>
      </div>

      <p class="hint">
        برای ویرایش اطلاعات هر ماه، آیکون ویرایش همان ردیف را انتخاب کنید.
        مجموع سهم چهار هفته باید ۱۰۰٪ باشد.
      </p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ماه</th>
              <th>وضعیت تارگت</th>
              <th>هدف فروش</th>
              <th>درصد تحقق پیش‌بینی</th>
              <th>پیش‌بینی</th>
              <th>هفته اول</th>
              <th>هفته دوم</th>
              <th>هفته سوم</th>
              <th>هفته چهارم</th>
              <th>عملیات</th>
            </tr>
          </thead>
          <tbody>
            ${monthNames.map((name, index) => {
              const month = index + 1;
              const item = map.get(month);
              const isLocked = item?.is_locked ?? false;
              const canEditTarget = isAdmin || !isLocked;

              const target = item?.target ?? 0;
              const achievement = item?.achievement_rate ?? 100;
              const shares = item?.weekly_shares ?? defaultShares;
              const forecast = target * achievement / 100;

              return `
                <tr data-month="${month}">
                  <td>${name}</td>
                  <td>
                    ${isAdmin
                      ? `<button
                          type="button"
                          class="icon-button small lock-toggle toggle-target-lock ${isLocked ? "locked" : "unlocked"}"
                          data-month="${month}"
                          data-locked="${isLocked}"
                          title="${isLocked ? "تارگت قفل‌شده" : "قفل‌کردن تارگت"}"
                          aria-label="${isLocked ? "تارگت قفل‌شده" : "قفل‌کردن تارگت"}">
                          <i class="fa-solid ${isLocked ? "fa-lock" : "fa-lock-open"}" aria-hidden="true"></i>
                        </button>`
                      : (isLocked ? "قفل‌شده" : "باز")}
                  </td>
                  <td>
                    <span class="display-value target-display">${money(target)}</span>
                    <input class="target edit-input form-control" type="number"
                      min="0" value="${target}"
                      ${canEditTarget ? "" : "disabled"}
                      hidden />
                  </td>
                  <td>
                    <span class="display-value achievement-display">${achievement}%</span>
                    <input class="achievement edit-input form-control" type="number"
                      min="0" max="200" value="${achievement}" hidden />
                  </td>
                  <td class="forecast">${money(forecast)}</td>
                  ${shares.map((share, i) => `
                    <td>
                      <span class="display-value share-display">${share}%</span>
                      <input class="share edit-input form-control" data-index="${i}"
                        type="number" min="0" max="100"
                        value="${share}" hidden />
                    </td>
                  `).join("")}
                  <td class="row-actions">
                    <button type="button"
                      class="icon-button primary small edit-month"
                      title="ویرایش ماه ${name}"
                      aria-label="ویرایش ماه ${name}">
                      <i class="fa-solid fa-pen" aria-hidden="true"></i>
                    </button>
                    <button type="button"
                      class="icon-button success small save-month"
                      title="ذخیره"
                      aria-label="ذخیره" hidden>
                      <i class="fa-solid fa-check" aria-hidden="true"></i>
                    </button>
                    <button type="button"
                      class="icon-button small cancel-month"
                      title="انصراف"
                      aria-label="انصراف" hidden>
                      <i class="fa-solid fa-xmark" aria-hidden="true"></i>
                    </button>
                  </td>
                </tr>
              `;
            }).join("")}
          </tbody>
        </table>
      </div>
    `;

    panel.querySelectorAll<HTMLTableRowElement>("tbody tr")
      .forEach(row => {
        const updateForecast = () => {
          const target = Number(
            row.querySelector<HTMLInputElement>(".target")?.value || 0
          );

          const achievement = Number(
            row.querySelector<HTMLInputElement>(".achievement")?.value || 0
          );

          const cell = row.querySelector(".forecast");
          if (cell) {
            cell.textContent = money(target * achievement / 100);
          }
        };

        const setEditMode = (editing: boolean) => {
          row.querySelectorAll<HTMLElement>(".display-value")
            .forEach(element => {
              element.hidden = editing;
            });

          row.querySelectorAll<HTMLInputElement>(".edit-input")
            .forEach(input => {
              input.hidden = !editing;
            });

          const editButton = row.querySelector<HTMLButtonElement>(".edit-month");
          const saveButton = row.querySelector<HTMLButtonElement>(".save-month");
          const cancelButton = row.querySelector<HTMLButtonElement>(".cancel-month");

          if (editButton) editButton.hidden = editing;
          if (saveButton) saveButton.hidden = !editing;
          if (cancelButton) cancelButton.hidden = !editing;
        };

        row.querySelector(".target")
          ?.addEventListener("input", updateForecast);

        row.querySelector(".achievement")
          ?.addEventListener("input", updateForecast);

        row.querySelector<HTMLButtonElement>(".edit-month")
          ?.addEventListener("click", () => {
            row.dataset.original = JSON.stringify({
              target: row.querySelector<HTMLInputElement>(".target")?.value,
              achievement: row.querySelector<HTMLInputElement>(".achievement")?.value,
              shares: Array.from(
                row.querySelectorAll<HTMLInputElement>(".share")
              ).map(input => input.value)
            });

            setEditMode(true);
          });

        row.querySelector<HTMLButtonElement>(".cancel-month")
          ?.addEventListener("click", () => {
            const original = JSON.parse(row.dataset.original || "{}");

            const targetInput = row.querySelector<HTMLInputElement>(".target");
            const achievementInput = row.querySelector<HTMLInputElement>(".achievement");

            if (targetInput) targetInput.value = original.target ?? "0";
            if (achievementInput) achievementInput.value = original.achievement ?? "100";

            row.querySelectorAll<HTMLInputElement>(".share")
              .forEach((input, index) => {
                input.value = original.shares?.[index] ?? "0";
              });

            updateForecast();
            setEditMode(false);
          });

        row.querySelector<HTMLButtonElement>(".save-month")
          ?.addEventListener("click", async () => {
            await saveAnnualPlan(row);
          });
      });

    panel.querySelectorAll<HTMLButtonElement>(".toggle-target-lock")
      .forEach(button => {
        button.addEventListener("click", async () => {
          const month = Number(button.dataset.month);
          const isLocked = button.dataset.locked === "true";
          const action = isLocked ? "بازکردن قفل" : "قفل کردن";

          if (!confirm(`${action} تارگت ماه ${month}?`)) return;

          button.disabled = true;
          try {
            await request(
              `/annual-plan/lock/${selectedYear}/${month}`,
              { method: isLocked ? "DELETE" : "PUT" }
            );
            await loadAnnualPlan();
            showMessage(`وضعیت قفل تارگت ماه ${month} تغییر کرد.`);
          } catch (error) {
            showMessage(String(error), true);
            button.disabled = false;
          }
        });
      });

  } catch (error) {
    showMessage(String(error), true);
  }
}

async function saveAnnualPlan(
  row: HTMLTableRowElement
): Promise<void> {
  const month = Number(row.dataset.month);

  const targetInput = row.querySelector<HTMLInputElement>(".target");
  const achievementInput = row.querySelector<HTMLInputElement>(".achievement");
  const saveButton = row.querySelector<HTMLButtonElement>(".save-month");

  if (!targetInput || !achievementInput || !saveButton) {
    showMessage("اطلاعات ماه برای ذخیره کامل نیست.", true);
    return;
  }

  const target = Number(targetInput.value);
  const achievement = Number(achievementInput.value);

  const shares = Array.from(
    row.querySelectorAll<HTMLInputElement>(".share")
  ).map(input => Number(input.value));

  if (!Number.isFinite(target) || target < 0) {
    showMessage("هدف فروش باید عددی معتبر و غیرمنفی باشد.", true);
    return;
  }

  if (
    !Number.isFinite(achievement) ||
    achievement < 0 ||
    achievement > 200
  ) {
    showMessage("درصد تحقق باید بین صفر تا ۲۰۰ باشد.", true);
    return;
  }

  if (
    shares.length !== 4 ||
    shares.some(value =>
      !Number.isFinite(value) || value < 0 || value > 100
    ) ||
    Math.abs(shares.reduce((a, b) => a + b, 0) - 100) > 0.01
  ) {
    showMessage(
      `مجموع سهم‌های هفته‌های ماه ${month} باید ۱۰۰٪ باشد و هر سهم بین صفر تا ۱۰۰ قرار بگیرد.`,
      true
    );
    return;
  }

  try {
    saveButton.disabled = true;

    await request(`/annual-plan/${selectedYear}`, {
      method: "PUT",
      body: JSON.stringify({
        year: selectedYear,
        months: [{
          month,
          target,
          achievement_rate: achievement,
          weekly_shares: shares
        }]
      })
    });

    showMessage(`برنامه ماه ${monthNames[month - 1]} ذخیره شد.`);
    await loadAnnualPlan();

  } catch (error) {
    showMessage(String(error), true);
    saveButton.disabled = false;
  }
}

// ---------------- Cash Flow ----------------




async function loadCashflow(): Promise<void> {
  const panel = document.querySelector<HTMLDivElement>("#cashflow");
  if (!panel) return;

  try {
    const data = await request<{
      year: number;
      weeks: Week[];
      carryover: {
        expected_cash_in: number;
      };
    }>(`/cashflow/${selectedYear}`);

    const totalForecastSales = data.weeks.reduce(
      (sum, week) => sum + week.forecast_sales, 0
    );

    const totalExpectedCashIn = data.weeks.reduce(
      (sum, week) => sum + week.expected_cash_in, 0
    );

    const totalActualCashIn = data.weeks.reduce(
      (sum, week) => sum + week.actual_cash_in, 0
    );

    const totalاختلاف = data.weeks.reduce(
      (sum, week) => sum + week.cash_in_variance, 0
    );

    panel.innerHTML = `
      <div class="section-heading">
        <h2>جریان نقدی سالانه ${data.year}</h2>
        <span class="hint">
          ${data.weeks.length} هفته | شنبه تا جمعه
        </span>
      </div>

      <div class="summary-grid">
        <div class="summary-card">
          <span>پیش‌بینی فروش سالانه</span>
          <strong>${money(totalForecastSales)}</strong>
        </div>

        <div class="summary-card">
          <span>وجه نقد مورد انتظار</span>
          <strong>${money(totalExpectedCashIn)}</strong>
        </div>

        <div class="summary-card">
          <span>دریافتی واقعی</span>
          <strong>${money(totalActualCashIn)}</strong>
        </div>

        <div class="summary-card">
          <span>اختلاف</span>
          <strong>${money(totalاختلاف)}</strong>
        </div>

        <div class="summary-card">
          <span>وصول انتقالی به دوره بعد</span>
          <strong>${money(data.carryover.expected_cash_in)}</strong>
        </div>
      </div>

      <p class="hint">
        برای مشاهده و ثبت دریافتی واقعی هر درگاه، جزئیات هفته را باز کنید.
        اختلاف = دریافتی واقعی منهای وجه نقد مورد انتظار.
      </p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>هفته</th>
              <th>تاریخ شروع</th>
              <th>تاریخ پایان</th>
              <th>پیش‌بینی فروش</th>
              <th>وجه نقد مورد انتظار</th>
              <th>دریافتی واقعی</th>
              <th>اختلاف</th>
              <th>جزئیات درگاه‌ها</th>
            </tr>
          </thead>

          <tbody>
            ${data.weeks.map(week => `
              <tr>
                <td>${week.week_number}</td>
                <td>${week.start_date_jalali}</td>
                <td>${week.end_date_jalali}</td>
                <td>${money(week.forecast_sales)}</td>
                <td>${money(week.expected_cash_in)}</td>
                <td>${money(week.actual_cash_in)}</td>
                <td>${money(week.cash_in_variance)}</td>
                <td>
                  <button
                    type="button"
                    class="toggle-gateway-details"
                    data-week="${week.week_number}"
                  >
                    مشاهده درگاه‌ها
                  </button>
                </td>
              </tr>

              <tr
                class="gateway-details-row"
                data-week="${week.week_number}"
                hidden
              >
                <td colspan="8">
                  <div class="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>درگاه پرداخت</th>
                          <th>وجه نقد مورد انتظار</th>
                          <th>دریافتی واقعی</th>
                          <th>اختلاف</th>
                        </tr>
                      </thead>

                      <tbody>
                        ${week.gateway_cash_ins.map(gateway => `
                          <tr
                            class="gateway-actual-item"
                            data-gateway-id="${gateway.gateway_id}"
                          >
                            <td>${gateway.name}</td>
                            <td>${money(gateway.expected_cash_in)}</td>
                            <td>
                              <input
                                class="gateway-actual form-control"
                                type="number"
                                min="0"
                                step="0.01"
                                value="${gateway.actual_cash_in ?? ""}"
                                placeholder="مبلغ به میلیارد تومان"
                              />
                            </td>
                            <td>
                              ${gateway.cash_in_variance === null
                                ? "—"
                                : money(gateway.cash_in_variance)}
                            </td>
                          </tr>
                        `).join("")}
                      </tbody>
                    </table>
                  </div>

                  <button
                    type="button"
                    class="save-gateway-actual"
                    data-week-start="${week.start_date}"
                  >
                    ذخیره دریافتی واقعی درگاه‌ها
                  </button>
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    `;

    // Expand / collapse Gateway details
    panel.querySelectorAll<HTMLButtonElement>(
      ".toggle-gateway-details"
    ).forEach(button => {
      button.addEventListener("click", () => {
        const weekNumber = button.dataset.week;
        const details = panel.querySelector<HTMLTableRowElement>(
          `.gateway-details-row[data-week="${weekNumber}"]`
        );

        if (!details) return;

        details.hidden = !details.hidden;
        button.textContent = details.hidden
          ? "مشاهده درگاه‌ها"
          : "بستن جزئیات درگاه‌ها";
      });
    });

    // Save دریافتی واقعی by Gateway
    panel.querySelectorAll<HTMLButtonElement>(
      ".save-gateway-actual"
    ).forEach(button => {
      button.addEventListener("click", async () => {
        const weekStartDate = button.dataset.weekStart;
        const detailsRow = button.closest<HTMLTableRowElement>(
          ".gateway-details-row"
        );

        if (!weekStartDate || !detailsRow) {
          showMessage("اطلاعات هفته معتبر نیست.", true);
          return;
        }

        const items = Array.from(
          detailsRow.querySelectorAll<HTMLTableRowElement>(
            ".gateway-actual-item"
          )
        );

        const gateways: {
          gateway_id: number;
          actual_amount: number;
        }[] = [];

        for (const item of items) {
          const gatewayId = Number(item.dataset.gatewayId);
          const input = item.querySelector<HTMLInputElement>(
            ".gateway-actual"
          );

          const rawValue = input?.value.trim() ?? "";

          if (
            !Number.isInteger(gatewayId) ||
            gatewayId <= 0 ||
            rawValue === ""
          ) {
            showMessage(
              "مبلغ دریافتی واقعی را برای تمام درگاه‌ها وارد کنید.",
              true
            );
            return;
          }

          const actualAmount = Number(rawValue);

          if (
            !Number.isFinite(actualAmount) ||
            actualAmount < 0
          ) {
            showMessage(
              "دریافتی واقعی must be a valid non-negative number.",
              true
            );
            return;
          }

          gateways.push({
            gateway_id: gatewayId,
            actual_amount: actualAmount
          });
        }

        if (gateways.length === 0) {
          showMessage("اطلاعاتی برای درگاه‌ها یافت نشد.", true);
          return;
        }

        button.disabled = true;

        try {
          await request("/cashflow/annual-actual-by-gateway", {
            method: "PUT",
            body: JSON.stringify({
              year: selectedYear,
              week_start_date: weekStartDate,
              gateways
            })
          });

          showMessage(
            `Gateway دریافتی واقعی for week ${weekStartDate} saved.`
          );

          await loadCashflow();

        } catch (error) {
          showMessage(String(error), true);
        } finally {
          button.disabled = false;
        }
      });
    });

  } catch (error) {
    showMessage(String(error), true);
  }
}


async function loadAnnualGatewayShares(): Promise<void> {
  const panel = document.querySelector<HTMLDivElement>(
    "#annual-gateway-shares"
  );

  if (!panel) return;

  try {
    const data = await request<AnnualGatewaySharesResponse>(
      `/gateways/annual-shares/${selectedYear}/${selectedMonth}`
    );

    const weeks = data.weeks;

    const groups: AnnualGatewayWeek[][] = [];

    for (let i = 0; i < weeks.length; i += 4) {
      groups.push(weeks.slice(i, i + 4));
    }

    panel.innerHTML = `
      <div class="section-heading">
        <h3>توزیع سهم Gatewayها</h3>
        <span class="hint">
          ${monthNames[selectedMonth - 1]} ${selectedYear}
        </span>
      </div>

      <p class="hint">
        سهم هر هفته برای تمام روزهای شنبه تا جمعه اعمال می‌شود.
        در صورت نبود سهم اختصاصی، سهم پیش‌فرض Gateway استفاده می‌شود.
      </p>

      ${groups.map((group, groupIndex) => `
        <div class="annual-gateway-period">
          <h4>دوره ${groupIndex + 1}</h4>

          <div class="annual-gateway-grid">
            ${group.map(week => `
              <div
                class="annual-gateway-week"
                data-week-start="${week.week_start_date}"
              >
                <h4>
                  هفته ${week.week_number}
                </h4>

                <p class="hint">
                  ${week.week_start_date}
                  <br />
                  تا ${week.week_end_date}
                </p>

                ${week.gateways.map(gateway => `
                <div
                  class="annual-gateway-item"
                  data-week-start="${week.week_start_date}"
                  data-gateway-id="${gateway.gateway_id}"
                >
                  <label>${gateway.name}</label>

                  <span class="display-value">
                    ${gateway.share_percent}%
                  </span>

                  <input
                    class="annual-gateway-share form-control"
                    type="number"
                    min="0"
                    max="100"
                    step="0.01"
                    value="${gateway.share_percent}"
                    hidden
                  />

                  <small>
                    ${gateway.is_custom
                      ? "اختصاصی"
                      : "پیش‌فرض"}
                  </small>
                </div>
              `).join("")}

              <div class="gateway-week-actions">
                <button
                  type="button"
                  class="icon-button primary small edit-week-shares"
                  title="ویرایش سهم هفته"
                  aria-label="ویرایش سهم هفته">
                  <i class="fa-solid fa-pen-to-square" aria-hidden="true"></i>
                </button>

                <button
                  type="button"
                  class="icon-button success small save-week-shares"
                  title="ذخیره سهم هفته"
                  aria-label="ذخیره سهم هفته"
                  hidden>
                  <i class="fa-solid fa-floppy-disk" aria-hidden="true"></i>
                </button>

                <button
                  type="button"
                  class="icon-button small cancel-week-shares"
                  title="انصراف از ویرایش"
                  aria-label="انصراف از ویرایش"
                  hidden>
                  <i class="fa-solid fa-xmark" aria-hidden="true"></i>
                </button>
              </div>

                <p class="share-total">
                  مجموع:
                  <strong>100%</strong>
                </p>
              </div>
            `).join("")}
          </div>
        </div>
      `).join("")}

    `;

    updateAnnualGatewayShareTotals(panel);

    panel.querySelectorAll<HTMLDivElement>(
      ".annual-gateway-week"
    ).forEach(weekElement => {
      const inputs = Array.from(
        weekElement.querySelectorAll<HTMLInputElement>(
          ".annual-gateway-share"
        )
      );

      const displays = Array.from(
        weekElement.querySelectorAll<HTMLElement>(
          ".display-value"
        )
      );

      const editButton = weekElement.querySelector<HTMLButtonElement>(
        ".edit-week-shares"
      )!;

      const saveButton = weekElement.querySelector<HTMLButtonElement>(
        ".save-week-shares"
      )!;

      const cancelButton = weekElement.querySelector<HTMLButtonElement>(
        ".cancel-week-shares"
      )!;

      let originalValues = inputs.map(input => input.value);

      const setEditMode = (editing: boolean) => {
        inputs.forEach(input => {
          input.hidden = !editing;
        });

        displays.forEach(display => {
          display.hidden = editing;
        });

        editButton.hidden = editing;
        saveButton.hidden = !editing;
        cancelButton.hidden = !editing;
      };

      editButton.addEventListener("click", () => {
        originalValues = inputs.map(input => input.value);
        setEditMode(true);
      });

      cancelButton.addEventListener("click", () => {
        inputs.forEach((input, index) => {
          input.value = originalValues[index];
        });

        delete weekElement.dataset.dirty;

        setEditMode(false);
        updateAnnualGatewayShareTotals(panel);
      });
      saveButton.addEventListener("click", async () => {
        await saveAnnualGatewayShares(weekElement);
      });
      inputs.forEach(input => {
        input.addEventListener("input", () => {
          weekElement.dataset.dirty = "true";
          updateAnnualGatewayShareTotals(panel);
        });
      });
    });


  } catch (error) {
    showMessage(String(error), true);
  }
}


function updateAnnualGatewayShareTotals(
  panel: HTMLElement
): void {
  panel.querySelectorAll<HTMLDivElement>(
    ".annual-gateway-week"
  ).forEach(weekElement => {
    const inputs = Array.from(
      weekElement.querySelectorAll<HTMLInputElement>(
        ".annual-gateway-share"
      )
    );

    const total = inputs.reduce(
      (sum, input) => sum + Number(input.value || 0),
      0
    );

    const totalElement = weekElement.querySelector(
      ".share-total strong"
    );

    if (totalElement) {
      totalElement.textContent = `${total.toFixed(2)}%`;
    }

    const valid = inputs.length > 0 &&
      inputs.every(input => {
        const value = Number(input.value);
        return Number.isFinite(value) && value >= 0 && value <= 100;
      }) &&
      Math.abs(total - 100) <= 0.01;

    weekElement.classList.toggle("share-invalid", !valid);
  });
}

async function saveAnnualGatewayShares(
  targetWeek?: HTMLDivElement
): Promise<void> {
  const panel = document.querySelector<HTMLDivElement>(
    "#annual-gateway-shares"
  );

  if (!panel) return;

  const weekElements = Array.from(
    panel.querySelectorAll<HTMLDivElement>(
      ".annual-gateway-week"
    )
    ).filter(weekElement =>
      targetWeek
        ? weekElement === targetWeek
        : weekElement.dataset.dirty === "true"
    );

  const weeks = [];

  for (const weekElement of weekElements) {
    const items = Array.from(
      weekElement.querySelectorAll<HTMLDivElement>(
        ".annual-gateway-item"
      )
    );

    if (items.length === 0) {
      showMessage("اطلاعات Gatewayهای یک هفته موجود نیست.", true);
      return;
    }

    const weekStartDate = weekElement.dataset.weekStart;

    if (!weekStartDate) {
      showMessage("تاریخ شروع هفته معتبر نیست.", true);
      return;
    }

    const gateways = items.map(item => ({
      gateway_id: Number(item.dataset.gatewayId),
      share_percent: Number(
        item.querySelector<HTMLInputElement>(
          ".annual-gateway-share"
        )?.value
      )
    }));

    const total = gateways.reduce(
      (sum, gateway) => sum + gateway.share_percent,
      0
    );

    const valid = gateways.every(gateway =>
      Number.isInteger(gateway.gateway_id) &&
      gateway.gateway_id > 0 &&
      Number.isFinite(gateway.share_percent) &&
      gateway.share_percent >= 0 &&
      gateway.share_percent <= 100
    );

    if (!valid || Math.abs(total - 100) > 0.01) {
      showMessage(
        `مجموع سهم درگاه‌های هفته ${weekStartDate} باید ۱۰۰٪ باشد.`,
        true
      );
      return;
    }

    weeks.push({
      week_start_date: weekStartDate,
      gateways
    });
  }

  if (weeks.length === 0) {
    showMessage("هفته‌ای برای ذخیره وجود ندارد.", true);
    return;
  }

  try {
    await request("/gateways/annual-shares", {
      method: "PUT",
      body: JSON.stringify({
        year: selectedYear,
        month: selectedMonth,
        weeks
      })
    });

    showMessage("سهم Gatewayهای هفته‌ها با موفقیت ذخیره شد.");

    await loadAnnualGatewayShares();

  } catch (error) {
    showMessage(String(error), true);
  }
}

// ---------------- Gateways ----------------

async function loadGateways(): Promise<void> {
  const panel = document.querySelector<HTMLDivElement>("#gateways");
  if (!panel) return;

  try {
    const gateways = await request<Gateway[]>("/gateways");

    panel.innerHTML = `
      <div class="section-heading">
        <h2>مدیریت درگاه‌ها</h2>
        <button id="add-gateway">افزودن درگاه</button>
      </div>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>نام درگاه</th>
              <th>سهم فروش (%)</th>
              <th>روز تسویه</th>
              <th>کارمزد (%)</th>
              <th>عملیات</th>
            </tr>
          </thead>
          <tbody>
            ${gateways.map(gateway => `
              <tr data-id="${gateway.id}">
              <td>
                <span class="display-value">${gateway.name}</span>
                <input class="name form-control" value="${gateway.name}" hidden />
              </td>
              <td>
                <span class="display-value">${gateway.share_percent}</span>
                <input class="share form-control" type="number"
                  min="0" max="100" value="${gateway.share_percent}" hidden />
              </td>
              <td>
                <span class="display-value">${gateway.settlement_days}</span>
                <input class="days form-control" type="number"
                  min="0" value="${gateway.settlement_days}" hidden />
              </td>
              <td>
                <span class="display-value">${gateway.fee_percent}</span>
                <input class="fee form-control" type="number"
                  min="0" max="100" step="0.01"
                  value="${gateway.fee_percent}" hidden />
              </td>                <td>
                  <div class="gateway-actions">
                    <button type="button"
                      class="icon-button primary small edit-gateway"
                      title="ویرایش درگاه"
                      aria-label="ویرایش درگاه">
                      <i class="fa-solid fa-pen-to-square" aria-hidden="true"></i>
                    </button>

                    <button type="button"
                      class="icon-button success small save-gateway"
                      title="ذخیره تغییرات"
                      aria-label="ذخیره تغییرات"
                      hidden>
                      <i class="fa-solid fa-floppy-disk" aria-hidden="true"></i>
                    </button>

                    <button type="button"
                      class="icon-button small cancel-gateway"
                      title="انصراف از ویرایش"
                      aria-label="انصراف از ویرایش"
                      hidden>
                      <i class="fa-solid fa-xmark" aria-hidden="true"></i>
                    </button>

                    <button type="button"
                      class="icon-button danger small delete-gateway"
                      title="حذف درگاه"
                      aria-label="حذف درگاه">
                      <i class="fa-solid fa-trash-can" aria-hidden="true"></i>
                    </button>
                  </div>
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>

      <div id="annual-gateway-shares"></div>
    `;

    panel.querySelectorAll<HTMLTableRowElement>("tbody tr")
      .forEach(row => {
        const id = Number(row.dataset.id);

        const nameInput = row.querySelector<HTMLInputElement>(".name")!;
        const shareInput = row.querySelector<HTMLInputElement>(".share")!;
        const daysInput = row.querySelector<HTMLInputElement>(".days")!;
        const feeInput = row.querySelector<HTMLInputElement>(".fee")!;

        const inputs = [
          nameInput,
          shareInput,
          daysInput,
          feeInput
        ];

        const displayValues = Array.from(
          row.querySelectorAll<HTMLElement>(".display-value")
        );

        const editButton = row.querySelector<HTMLButtonElement>(".edit-gateway")!;
        const saveButton = row.querySelector<HTMLButtonElement>(".save-gateway")!;
        const cancelButton = row.querySelector<HTMLButtonElement>(".cancel-gateway")!;
        const deleteButton = row.querySelector<HTMLButtonElement>(".delete-gateway")!;

        let originalValues = inputs.map(input => input.value);

        const setEditMode = (editing: boolean) => {
          inputs.forEach(input => {
            input.hidden = !editing;
            input.readOnly = !editing;
          });

          displayValues.forEach(element => {
            element.hidden = editing;
          });

          editButton.hidden = editing;
          saveButton.hidden = !editing;
          cancelButton.hidden = !editing;
          deleteButton.hidden = editing;
        };

        editButton.addEventListener("click", () => {
          originalValues = inputs.map(input => input.value);
          setEditMode(true);
          nameInput.focus();
        });

        cancelButton.addEventListener("click", () => {
          inputs.forEach((input, index) => {
            input.value = originalValues[index];
          });

          setEditMode(false);
        });

        saveButton.addEventListener("click", async () => {
          if (!nameInput.value.trim()) {
            showMessage("نام درگاه نمی‌تواند خالی باشد.", true);
            return;
          }

          if (
            Number(shareInput.value) < 0 ||
            Number(shareInput.value) > 100 ||
            Number(daysInput.value) < 0 ||
            Number(feeInput.value) < 0 ||
            Number(feeInput.value) > 100
          ) {
            showMessage("مقادیر واردشده معتبر نیستند.", true);
            return;
          }

          try {
            saveButton.disabled = true;

            await request(`/gateways/${id}`, {
              method: "PUT",
              body: JSON.stringify({
                name: nameInput.value.trim(),
                share_percent: Number(shareInput.value),
                settlement_days: Number(daysInput.value),
                fee_percent: Number(feeInput.value)
              })
            });

            showMessage("درگاه ذخیره شد.");
            await loadGateways();
          } catch (error) {
            showMessage(String(error), true);
            saveButton.disabled = false;
          }
        });

        deleteButton.addEventListener("click", async () => {
          if (!confirm("درگاه غیرفعال شود؟")) return;

          try {
            await request(`/gateways/${id}`, {
              method: "DELETE"
            });

            showMessage("درگاه غیرفعال شد.");
            await loadGateways();
          } catch (error) {
            showMessage(String(error), true);
          }
        });
      });

    document.querySelector("#add-gateway")
      ?.addEventListener("click", addGateway);

    await loadAnnualGatewayShares();

  } catch (error) {
    showMessage(String(error), true);
  }
}

async function addGateway(): Promise<void> {
  const name = prompt("نام درگاه:");
  if (!name) return;

  try {
    await request("/gateways", {
      method: "POST",
      body: JSON.stringify({
        name,
        share_percent: 0,
        settlement_days: 1,
        fee_percent: 0
      })
    });

    loadGateways();
  } catch (error) {
    showMessage(String(error), true);
  }
}

// ---------------- Marketing Budget ----------------

type Medium = {
  id: number;
  name: string;
};

type MarketingData = {
  excluded_medium_ids: number[];
  items: Array<{
    medium_id: number;
    medium: string;
    week_number: number;
    approved_budget: number;
    actual_spend: number;
    remaining_budget: number;
  }>;
  summary: {
    total_budget: number;
    total_actual: number;
    remaining_budget: number;
    consumption_percent: number;
  };
};

type MarketingLock = {
  year: number;
  month: number;
  is_locked: boolean;
  locked_by: number | null;
  locked_at: string | null;
  unlocked_by: number | null;
  unlocked_at: string | null;
};


async function loadMarketing(): Promise<void> {
  const panel = document.querySelector<HTMLDivElement>("#marketing");
  if (!panel) return;

  try {
    const [media, data, lock] = await Promise.all([
      request<Medium[]>("/marketing/media"),
      request<MarketingData>(`/marketing/${selectedYear}/${selectedMonth}`),
      request<MarketingLock>(`/marketing/lock/${selectedYear}/${selectedMonth}`)
    ]);

    const isAdmin = currentUser?.role === "admin";
    const isLocked = lock.is_locked;
    const canEditApprovedBudget = isAdmin || !isLocked;

    const visibleMedia = media.filter(
      medium => !data.excluded_medium_ids.includes(medium.id)
    );

    const lookup = new Map(
      data.items.map(item => [
        `${item.medium_id}-${item.week_number}`,
        item
      ])
    );

    panel.innerHTML = `
      <div class="section-heading">
        <h2>بودجه و هزینه‌کرد تبلیغات</h2>
        <div>
          <button id="initialize-media" class="secondary">
            ایجاد مدیاهای پیش‌فرض
          </button>
          <button id="add-medium">افزودن مدیا</button>
        </div>
      </div>

      <div class="marketing-lock-status">
        <span>
          وضعیت ماه:
          <strong>${isLocked ? "قفل‌شده" : "باز"}</strong>
        </span>
        ${isAdmin ? `
          <button
            id="toggle-month-lock"
            class="icon-button small lock-toggle ${isLocked ? "locked" : "unlocked"}"
            type="button"
            title="${isLocked ? "بازکردن قفل ماه" : "قفل‌کردن ماه"}"
            aria-label="${isLocked ? "بازکردن قفل ماه" : "قفل‌کردن ماه"}">
            <i class="fa-solid ${isLocked ? "fa-lock" : "fa-lock-open"}" aria-hidden="true"></i>
          </button>
        ` : ""}
      </div>

      <div class="summary-grid">
        <div class="summary-card">
          <span>بودجه مصوب</span>
          <strong>${money(data.summary.total_budget)}</strong>
        </div>
        <div class="summary-card">
          <span>هزینه واقعی</span>
          <strong>${money(data.summary.total_actual)}</strong>
        </div>
        <div class="summary-card">
          <span>مانده بودجه</span>
          <strong>${money(data.summary.remaining_budget)}</strong>
        </div>
        <div class="summary-card">
          <span>درصد مصرف</span>
          <strong>${data.summary.consumption_percent.toFixed(1)}%</strong>
        </div>
      </div>

      <div class="table-wrap">
        <table class="marketing-matrix">
          <thead>
            <tr>
              <th rowspan="2">مدیا</th>
              ${[1, 2, 3, 4].map(week => `
                <th colspan="4">هفته ${week}</th>
              `).join("")}
            </tr>
            <tr>
              ${[1, 2, 3, 4].map(() => `
                <th>بودجه مصوب</th>
                <th>هزینه واقعی</th>
                <th>مانده</th>
                <th>عملیات</th>
              `).join("")}
            </tr>
          </thead>

          <tbody>
            ${visibleMedia.map(medium => `
              <tr data-medium="${medium.id}">
                <td class="medium-name">
                  <span>${medium.name}</span>
                  ${isAdmin ? `
                    <button
                      type="button"
                      class="icon-button danger small remove-medium-month"
                      data-medium-id="${medium.id}"
                      title="حذف مدیا از این ماه"
                      aria-label="حذف مدیا از این ماه">
                      <i class="fa-solid fa-trash-can" aria-hidden="true"></i>
                    </button>
                  ` : ""}
                </td>

                ${[1, 2, 3, 4].map(week => {
                  const item = lookup.get(`${medium.id}-${week}`);
                  const budget = item?.approved_budget ?? 0;
                  const spend = item?.actual_spend ?? 0;

                  return `
                    <td>
                      <span class="budget-display" data-week="${week}">
                        ${money(budget)}
                      </span>
                      <input
                        class="budget form-control"
                        data-week="${week}"
                        type="number"
                        min="0"
                        step="any"
                        value="${budget}"
                        hidden
                        ${canEditApprovedBudget ? "" : "disabled"}
                      />
                    </td>

                    <td>
                      <span class="spend-display" data-week="${week}">
                        ${money(spend)}
                      </span>
                      <input
                        class="spend form-control"
                        data-week="${week}"
                        type="number"
                        min="0"
                        step="any"
                        value="${spend}"
                        hidden
                      />
                    </td>

                    <td class="remaining" data-week="${week}">
                      ${money(budget - spend)}
                    </td>

                    <td class="marketing-actions" data-week="${week}">
                      <button
                        type="button"
                        class="icon-button primary small edit-budget"
                        data-week="${week}"
                        title="ویرایش هفته ${week}"
                        aria-label="ویرایش هفته ${week}">
                        <i class="fa-solid fa-pen" aria-hidden="true"></i>
                      </button>

                      <button
                        type="button"
                        class="icon-button success small save-budget"
                        data-week="${week}"
                        title="ذخیره"
                        aria-label="ذخیره"
                        hidden>
                        <i class="fa-solid fa-floppy-disk" aria-hidden="true"></i>
                      </button>

                      <button
                        type="button"
                        class="icon-button danger small cancel-budget"
                        data-week="${week}"
                        title="انصراف"
                        aria-label="انصراف"
                        hidden>
                        <i class="fa-solid fa-xmark" aria-hidden="true"></i>
                      </button>
                    </td>
                  `;
                }).join("")}
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    `;

    panel.querySelectorAll<HTMLButtonElement>(
      ".remove-medium-month"
    ).forEach(button => {
      button.addEventListener("click", async () => {
        const mediumId = Number(button.dataset.mediumId);
        const medium = media.find(item => item.id === mediumId);
        if (!medium) return;

        if (!confirm(
          `مدیای «${medium.name}» از بودجه ${selectedYear}/${selectedMonth} حذف شود؟`
        )) return;

        button.disabled = true;

        try {
          await request(
            `/marketing/media/${mediumId}/exclusion/${selectedYear}/${selectedMonth}`,
            { method: "PUT" }
          );
          showMessage("مدیا از بودجه این ماه حذف شد.");
          await loadMarketing();
        } catch (error) {
          showMessage(String(error), true);
          button.disabled = false;
        }
      });
    });

    panel.querySelector("#initialize-media")
      ?.addEventListener("click", async () => {
        try {
          await request("/marketing/initialize", { method: "POST" });
          await loadMarketing();
        } catch (error) {
          showMessage(String(error), true);
        }
      });

    panel.querySelector("#add-medium")
      ?.addEventListener("click", addMedium);

    panel.querySelector("#toggle-month-lock")
      ?.addEventListener("click", async () => {
        const action = isLocked ? "بازکردن قفل" : "قفل‌کردن";

        if (!confirm(`${action} بودجه این ماه را تأیید می‌کنید؟`)) return;

        const button = panel.querySelector<HTMLButtonElement>(
          "#toggle-month-lock"
        );
        if (button) button.disabled = true;

        try {
          if (isLocked) {
            await request(
              `/marketing/lock/${selectedYear}/${selectedMonth}`,
              { method: "DELETE" }
            );
          } else {
            await request(
              `/marketing/lock/${selectedYear}/${selectedMonth}`,
              { method: "PUT" }
            );
          }

          showMessage(`عملیات ${action} با موفقیت انجام شد.`);
          await loadMarketing();
        } catch (error) {
          showMessage(String(error), true);
          if (button) button.disabled = false;
        }
      });

    panel.querySelectorAll<HTMLTableRowElement>(
      ".marketing-matrix tbody tr"
    ).forEach(row => {
      const getInput = (
        selector: string
      ): HTMLInputElement | null =>
        row.querySelector<HTMLInputElement>(selector);

      [1, 2, 3, 4].forEach(week => {
        const budgetInput = getInput(`.budget[data-week="${week}"]`);
        const spendInput = getInput(`.spend[data-week="${week}"]`);

        const budgetDisplay = row.querySelector<HTMLElement>(
          `.budget-display[data-week="${week}"]`
        );
        const spendDisplay = row.querySelector<HTMLElement>(
          `.spend-display[data-week="${week}"]`
        );
        const remaining = row.querySelector<HTMLElement>(
          `.remaining[data-week="${week}"]`
        );

        const editButton = row.querySelector<HTMLButtonElement>(
          `.edit-budget[data-week="${week}"]`
        );
        const saveButton = row.querySelector<HTMLButtonElement>(
          `.save-budget[data-week="${week}"]`
        );
        const cancelButton = row.querySelector<HTMLButtonElement>(
          `.cancel-budget[data-week="${week}"]`
        );

        if (
          !budgetInput || !spendInput ||
          !budgetDisplay || !spendDisplay ||
          !remaining || !editButton ||
          !saveButton || !cancelButton
        ) return;

        let originalBudget = budgetInput.value;
        let originalSpend = spendInput.value;

        const updateRemaining = () => {
          remaining.textContent = money(
            Number(budgetInput.value) - Number(spendInput.value)
          );
        };

        const setEditing = (editing: boolean) => {
          budgetDisplay.hidden = editing;
          spendDisplay.hidden = editing;
          budgetInput.hidden = !editing;
          spendInput.hidden = !editing;

          editButton.hidden = editing;
          saveButton.hidden = !editing;
          cancelButton.hidden = !editing;
        };

        budgetInput.addEventListener("input", updateRemaining);
        spendInput.addEventListener("input", updateRemaining);

        editButton.addEventListener("click", () => {
          originalBudget = budgetInput.value;
          originalSpend = spendInput.value;
          setEditing(true);
        });

        cancelButton.addEventListener("click", () => {
          budgetInput.value = originalBudget;
          spendInput.value = originalSpend;
          updateRemaining();
          setEditing(false);
        });

        saveButton.addEventListener("click", async () => {
          const mediumId = Number(row.dataset.medium);
          const approvedBudget = Number(budgetInput.value);
          const actualSpend = Number(spendInput.value);

          if (
            !Number.isFinite(approvedBudget) ||
            !Number.isFinite(actualSpend) ||
            approvedBudget < 0 ||
            actualSpend < 0
          ) {
            showMessage(
              "مقادیر بودجه و هزینه باید معتبر و غیرمنفی باشند.",
              true
            );
            return;
          }

          if (!canEditApprovedBudget &&
              budgetInput.value !== originalBudget) {
            showMessage(
              "در ماه قفل‌شده امکان تغییر بودجه مصوب برای کاربر عادی وجود ندارد.",
              true
            );
            budgetInput.value = originalBudget;
            updateRemaining();
            return;
          }

          saveButton.disabled = true;
          cancelButton.disabled = true;

          try {
            if (canEditApprovedBudget) {
              await request("/marketing/budget/approved", {
                method: "PUT",
                body: JSON.stringify({
                  year: selectedYear,
                  month: selectedMonth,
                  medium_id: mediumId,
                  week_number: week,
                  approved_budget: approvedBudget
                })
              });
            }

            await request("/marketing/budget/actual", {
              method: "PUT",
              body: JSON.stringify({
                year: selectedYear,
                month: selectedMonth,
                medium_id: mediumId,
                week_number: week,
                actual_spend: actualSpend
              })
            });

            showMessage(`اطلاعات هفته ${week} ذخیره شد.`);
            await loadMarketing();
          } catch (error) {
            showMessage(String(error), true);
            saveButton.disabled = false;
            cancelButton.disabled = false;
          }
        });
      });
    });

  } catch (error) {
    showMessage(String(error), true);
  }
}


async function addMedium(): Promise<void> {
  const name = prompt("نام مدیای جدید:");
  if (!name) return;

  try {
    await request("/marketing/media", {
      method: "POST",
      body: JSON.stringify({ name })
    });

    loadMarketing();
  } catch (error) {
    showMessage(String(error), true);
  }
}

// ---------------- Start ----------------

initializeAuth();
