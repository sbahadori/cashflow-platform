
/// <reference types="vite/client" />
import "./style.css";
const API = "/api";

type MonthlyPlan = {
  month: number;
  target: number;
  achievement_rate: number;
  forecast?: number;
  weekly_shares: number[];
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
        <p>Cash Flow Management Platform</p>

        <label for="login-username">نام کاربری</label>
        <input id="login-username" name="username"
               type="text" required autocomplete="username" />

        <label for="login-password">رمز عبور</label>
        <input id="login-password" name="password"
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
  return `<input type="number" min="${min}" step="${step}" value="${value}" />`;
}

function renderLayout(): void {
  const app = document.querySelector<HTMLDivElement>("#app");

  if (!app) return;

  app.innerHTML = `
    <header class="topbar">
      <div>
        <h1>مدیریت جریان نقدی</h1>
        <p>Cash Flow Management Platform</p>
      </div>
      <div class="period">
        <label>سال شمسی</label>
        <input id="year" type="number" value="${selectedYear}" />
        <label>ماه</label>
        <select id="month">
          ${monthNames.map((name, index) =>
            `<option value="${index + 1}"
              ${index + 1 === selectedMonth ? "selected" : ""}>
              ${name}
            </option>`
          ).join("")}
        </select>
      </div>
      <div class="auth-user">
        <span>${currentUser?.username ?? ""} (${currentUser?.role === "admin" ? "مدیر" : "کاربر"})</span>
        <button id="logout-button" class="secondary" type="button">خروج</button>
      </div>    </header>

    <nav class="tabs">
      <button data-tab="annual" class="active">برنامه سالانه</button>
      <button data-tab="cashflow">Cash Flow</button>
      <button data-tab="gateways">Gatewayها</button>
      <button data-tab="marketing">بودجه تبلیغات</button>
    </nav>

    <main>
      <section id="annual" class="panel"></section>
      <section id="cashflow" class="panel hidden"></section>
      <section id="gateways" class="panel hidden"></section>
      <section id="marketing" class="panel hidden"></section>
    </main>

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

    panel.innerHTML = `
      <div class="section-heading">
        <h2>برنامه سالانه فروش</h2>
        <button id="save-annual">ذخیره برنامه</button>
      </div>

      <p class="hint">
        سهم پیش‌فرض ماه‌ها ۳۰٪، ۲۵٪، ۲۰٪ و ۲۵٪ است.
        می‌توانید سهم هر ماه را جداگانه تغییر دهید.
      </p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ماه</th>
              <th>Target</th>
              <th>درصد تحقق پیش‌بینی</th>
              <th>Forecast</th>
              <th>هفته اول</th>
              <th>هفته دوم</th>
              <th>هفته سوم</th>
              <th>هفته چهارم</th>
            </tr>
          </thead>
          <tbody>
            ${monthNames.map((name, index) => {
              const month = index + 1;
              const item = map.get(month);

              const target = item?.target ?? 0;
              const achievement = item?.achievement_rate ?? 100;
              const shares = item?.weekly_shares ?? defaultShares;
              const forecast = target * achievement / 100;

              return `
                <tr data-month="${month}">
                  <td>${name}</td>
                  <td><input class="target" type="number"
                    min="0" value="${target}" /></td>
                  <td><input class="achievement" type="number"
                    min="0" max="200" value="${achievement}" /></td>
                  <td class="forecast">${money(forecast)}</td>
                  ${shares.map((share, i) => `
                    <td>
                      <input class="share" data-index="${i}"
                        type="number" min="0" max="100"
                        value="${share}" />
                    </td>
                  `).join("")}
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

        row.querySelector(".target")
          ?.addEventListener("input", updateForecast);

        row.querySelector(".achievement")
          ?.addEventListener("input", updateForecast);
      });

    document.querySelector("#save-annual")
      ?.addEventListener("click", saveAnnualPlan);

  } catch (error) {
    showMessage(String(error), true);
  }
}

async function saveAnnualPlan(): Promise<void> {
  const rows = document.querySelectorAll<HTMLTableRowElement>(
    "#annual tbody tr"
  );

  const months: MonthlyPlan[] = [];

  rows.forEach(row => {
    const month = Number(row.dataset.month);

    const target = Number(
      row.querySelector<HTMLInputElement>(".target")?.value || 0
    );

    const achievement = Number(
      row.querySelector<HTMLInputElement>(".achievement")?.value || 100
    );

    const shares = Array.from(
      row.querySelectorAll<HTMLInputElement>(".share")
    ).map(input => Number(input.value));

    if (
      shares.length !== 4 ||
      Math.abs(shares.reduce((a, b) => a + b, 0) - 100) > 0.01
    ) {
      throw new Error(
        `مجموع سهم‌های هفته‌های ماه ${month} باید ۱۰۰ باشد.`
      );
    }

    months.push({
      month,
      target,
      achievement_rate: achievement,
      weekly_shares: shares
    });
  });

  try {
    await request(`/annual-plan/${selectedYear}`, {
      method: "PUT",
      body: JSON.stringify({
        year: selectedYear,
        months
      })
    });

    showMessage("برنامه سالانه ذخیره شد.");
  } catch (error) {
    showMessage(String(error), true);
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

    const totalVariance = data.weeks.reduce(
      (sum, week) => sum + week.cash_in_variance, 0
    );

    panel.innerHTML = `
      <div class="section-heading">
        <h2>Annual Cash Flow ${data.year}</h2>
        <span class="hint">
          ${data.weeks.length} weeks | Saturday to Friday
        </span>
      </div>

      <div class="summary-grid">
        <div class="summary-card">
          <span>Annual Forecast Sales</span>
          <strong>${money(totalForecastSales)}</strong>
        </div>

        <div class="summary-card">
          <span>Expected Cash In</span>
          <strong>${money(totalExpectedCashIn)}</strong>
        </div>

        <div class="summary-card">
          <span>Actual Cash In</span>
          <strong>${money(totalActualCashIn)}</strong>
        </div>

        <div class="summary-card">
          <span>Variance</span>
          <strong>${money(totalVariance)}</strong>
        </div>

        <div class="summary-card">
          <span>Cash In Carryover</span>
          <strong>${money(data.carryover.expected_cash_in)}</strong>
        </div>
      </div>

      <p class="hint">
        Expand each week to view and enter Actual Cash In by Gateway.
        Variance = Actual - Expected.
      </p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Week</th>
              <th>Start Date</th>
              <th>End Date</th>
              <th>Forecast Sales</th>
              <th>Expected Cash In</th>
              <th>Actual Cash In</th>
              <th>Variance</th>
              <th>Gateway Details</th>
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
                    View Gateways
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
                          <th>Gateway</th>
                          <th>Expected Cash In</th>
                          <th>Actual Cash In</th>
                          <th>Variance</th>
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
                                class="gateway-actual"
                                type="number"
                                min="0"
                                step="0.01"
                                value="${gateway.actual_cash_in ?? ""}"
                                placeholder="Enter actual"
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
                    Save Gateway Actuals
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
          ? "View Gateways"
          : "Hide Gateways";
      });
    });

    // Save Actual Cash In by Gateway
    panel.querySelectorAll<HTMLButtonElement>(
      ".save-gateway-actual"
    ).forEach(button => {
      button.addEventListener("click", async () => {
        const weekStartDate = button.dataset.weekStart;
        const detailsRow = button.closest<HTMLTableRowElement>(
          ".gateway-details-row"
        );

        if (!weekStartDate || !detailsRow) {
          showMessage("Invalid week information.", true);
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
              "Enter an Actual Cash In value for every Gateway.",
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
              "Actual Cash In must be a valid non-negative number.",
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
          showMessage("No Gateway data found.", true);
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
            `Gateway Actual Cash In for week ${weekStartDate} saved.`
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

                    <input
                      class="annual-gateway-share"
                      type="number"
                      min="0"
                      max="100"
                      step="0.01"
                      value="${gateway.share_percent}"
                    />

                    <small>
                      ${gateway.is_custom
                        ? "اختصاصی"
                        : "پیش‌فرض"}
                    </small>
                  </div>
                `).join("")}

                <p class="share-total">
                  مجموع:
                  <strong>100%</strong>
                </p>
              </div>
            `).join("")}
          </div>
        </div>
      `).join("")}

      <div class="section-heading">
        <button id="save-annual-gateway-shares">
          ذخیره سهم هفته‌ها
        </button>
      </div>
    `;

    updateAnnualGatewayShareTotals(panel);

    panel.querySelectorAll<HTMLInputElement>(
      ".annual-gateway-share"
    ).forEach(input => {
      input.addEventListener("input", () => {
        const weekElement = input.closest<HTMLElement>(
          ".annual-gateway-week"
        );

        if (weekElement) {
          weekElement.dataset.dirty = "true";
        }

        updateAnnualGatewayShareTotals(panel);
      });
    });

    panel.querySelector("#save-annual-gateway-shares")
      ?.addEventListener("click", saveAnnualGatewayShares);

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

async function saveAnnualGatewayShares(): Promise<void> {
  const panel = document.querySelector<HTMLDivElement>(
    "#annual-gateway-shares"
  );

  if (!panel) return;

  const weekElements = Array.from(
    panel.querySelectorAll<HTMLDivElement>(
      ".annual-gateway-week"
    )
  ).filter(weekElement => weekElement.dataset.dirty === "true");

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
        `مجموع سهم Gatewayهای هفته ${weekStartDate} باید ۱۰۰٪ باشد.`,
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

  const button = panel.querySelector<HTMLButtonElement>(
    "#save-annual-gateway-shares"
  );

  if (button) button.disabled = true;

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
  } finally {
    if (button) button.disabled = false;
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
        <h2>مدیریت Gatewayها</h2>
        <button id="add-gateway">افزودن Gateway</button>
      </div>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>نام Gateway</th>
              <th>سهم فروش (%)</th>
              <th>روز تسویه</th>
              <th>کارمزد (%)</th>
              <th>عملیات</th>
            </tr>
          </thead>
          <tbody>
            ${gateways.map(gateway => `
              <tr data-id="${gateway.id}">
                <td><input class="name" value="${gateway.name}" /></td>
                <td><input class="share" type="number"
                  min="0" max="100" value="${gateway.share_percent}" /></td>
                <td><input class="days" type="number"
                  min="0" value="${gateway.settlement_days}" /></td>
                <td><input class="fee" type="number"
                  min="0" max="100" step="0.01"
                  value="${gateway.fee_percent}" /></td>
                <td>
                  <button class="save-gateway">ذخیره</button>
                  <button class="delete-gateway secondary">حذف</button>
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

        row.querySelector(".save-gateway")
          ?.addEventListener("click", async () => {
            try {
              await request(`/gateways/${id}`, {
                method: "PUT",
                body: JSON.stringify({
                  name: row.querySelector<HTMLInputElement>(".name")!.value,
                  share_percent: Number(
                    row.querySelector<HTMLInputElement>(".share")!.value
                  ),
                  settlement_days: Number(
                    row.querySelector<HTMLInputElement>(".days")!.value
                  ),
                  fee_percent: Number(
                    row.querySelector<HTMLInputElement>(".fee")!.value
                  )
                })
              });

              showMessage("Gateway ذخیره شد.");
            } catch (error) {
              showMessage(String(error), true);
            }
          });

        row.querySelector(".delete-gateway")
          ?.addEventListener("click", async () => {
            if (!confirm("Gateway غیرفعال شود؟")) return;

            await request(`/gateways/${id}`, {
              method: "DELETE"
            });

            loadGateways();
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
  const name = prompt("نام Gateway:");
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
      request<MarketingData>(
        `/marketing/${selectedYear}/${selectedMonth}`
      ),
      request<MarketingLock>(
        `/marketing/lock/${selectedYear}/${selectedMonth}`
      )
    ]);

    const isAdmin = currentUser?.role === "admin";
    const isLocked = lock.is_locked;
    const canEditApprovedBudget = isAdmin || !isLocked;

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
          <button id="toggle-month-lock" class="secondary" type="button">
            ${isLocked ? "بازکردن قفل ماه" : "قفل‌کردن ماه"}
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
                <th>ذخیره</th>
              `).join("")}
            </tr>
          </thead>

          <tbody>
            ${media.map(medium => `
              <tr data-medium="${medium.id}">
                <td class="medium-name">${medium.name}</td>

                ${[1, 2, 3, 4].map(week => {
                  const item = lookup.get(`${medium.id}-${week}`);

                  return `
                    <td>
                      <input
                        class="budget"
                        data-week="${week}"
                        type="number"
                        min="0"
                        value="${item?.approved_budget ?? 0}"
                        ${canEditApprovedBudget ? "" : "disabled"}
                      />
                    </td>

                    <td>
                      <input
                        class="spend"
                        data-week="${week}"
                        type="number"
                        min="0"
                        value="${item?.actual_spend ?? 0}"
                      />
                    </td>

                    <td class="remaining"
                        data-week="${week}">
                      ${money(item?.remaining_budget ?? 0)}
                    </td>

                    <td>
                      <button
                        class="save-budget"
                        data-week="${week}">
                        ذخیره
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

    panel.querySelector("#initialize-media")
      ?.addEventListener("click", async () => {
        try {
          await request("/marketing/initialize", {
            method: "POST"
          });
          loadMarketing();
        } catch (error) {
          showMessage(String(error), true);
        }
      });

    panel.querySelector("#add-medium")
      ?.addEventListener("click", addMedium);

    panel.querySelector("#toggle-month-lock")
      ?.addEventListener("click", async () => {
        const action = isLocked ? "بازکردن قفل" : "قفل‌کردن";

        if (!confirm(`${action} بودجه این ماه را تأیید می‌کنید؟`)) {
          return;
        }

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
      [1, 2, 3, 4].forEach(week => {
        const budgetInput = row.querySelector<HTMLInputElement>(
          `.budget[data-week="${week}"]`
        );

        const spendInput = row.querySelector<HTMLInputElement>(
          `.spend[data-week="${week}"]`
        );

        const remaining = row.querySelector<HTMLElement>(
          `.remaining[data-week="${week}"]`
        );

        if (!budgetInput || !spendInput) return;

        const updateRemaining = () => {
          const value =
            Number(budgetInput.value) -
            Number(spendInput.value);

          if (remaining) {
            remaining.textContent = money(value);
          }
        };

        budgetInput.addEventListener("input", updateRemaining);
        spendInput.addEventListener("input", updateRemaining);
      });
    });

    panel.querySelectorAll<HTMLButtonElement>(
      ".save-budget"
    ).forEach(button => {
      button.addEventListener("click", async () => {
        const row = button.closest<HTMLTableRowElement>("tr");
        if (!row) return;

        const week = Number(button.dataset.week);
        const mediumId = Number(row.dataset.medium);

        const budgetInput = row.querySelector<HTMLInputElement>(
          `.budget[data-week="${week}"]`
        );

        const spendInput = row.querySelector<HTMLInputElement>(
          `.spend[data-week="${week}"]`
        );

        if (!budgetInput || !spendInput) return;

        const approvedBudget = Number(budgetInput.value);
        const actualSpend = Number(spendInput.value);

        if (
          !Number.isFinite(approvedBudget) ||
          !Number.isFinite(actualSpend) ||
          approvedBudget < 0 ||
          actualSpend < 0
        ) {
          showMessage("مقادیر بودجه و هزینه باید معتبر و غیرمنفی باشند.", true);
          return;
        }

        try {
          button.disabled = true;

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
          button.disabled = false;
        }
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












