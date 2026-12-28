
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

type Week = {
  week_number: number;
  start_date: string;
  end_date: string;
  start_date_jalali: string;
  end_date_jalali: string;
  forecast_sales: number;
  expected_cash_in: number;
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
    </header>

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
        <h2>Cash Flow سالانه ${data.year}</h2>
        <span class="hint">
          ${data.weeks.length} هفته | شنبه تا جمعه
        </span>
      </div>

      <div class="summary-grid">
        <div class="summary-card">
          <span>Forecast فروش سال</span>
          <strong>${money(totalForecastSales)}</strong>
        </div>

        <div class="summary-card">
          <span>Cash In پیش‌بینی‌شده</span>
          <strong>${money(totalExpectedCashIn)}</strong>
        </div>

        <div class="summary-card">
          <span>Cash In واقعی</span>
          <strong>${money(totalActualCashIn)}</strong>
        </div>

        <div class="summary-card">
          <span>Variance</span>
          <strong>${money(totalVariance)}</strong>
        </div>

        <div class="summary-card">
          <span>وصول خارج از افق سال</span>
          <strong>${money(data.carryover.expected_cash_in)}</strong>
        </div>
      </div>

      <p class="hint">
        مقدار Actual را برای هر هفته وارد کنید و ذخیره را بزنید.
        اختلاف برابر Actual منهای Expected Cash In است.
      </p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>هفته</th>
              <th>از تاریخ</th>
              <th>تا تاریخ</th>
              <th>Forecast فروش</th>
              <th>Cash In پیش‌بینی</th>
              <th>Cash In واقعی</th>
              <th>Variance</th>
              <th>عملیات</th>
            </tr>
          </thead>

          <tbody>
            ${data.weeks.map(week => `
              <tr data-week-start="${week.start_date}">
                <td>${week.week_number}</td>
                <td>${week.start_date_jalali}</td>
                <td>${week.end_date_jalali}</td>
                <td>${money(week.forecast_sales)}</td>
                <td>${money(week.expected_cash_in)}</td>
                <td>
                  <input
                    class="actual"
                    type="number"
                    min="0"
                    step="0.01"
                    value="${week.actual_cash_in}"
                  />
                </td>
                <td>${money(week.cash_in_variance)}</td>
                <td>
                  <button class="save-actual">ذخیره</button>
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    `;

    panel.querySelectorAll<HTMLTableRowElement>("tbody tr")
      .forEach(row => {
        row.querySelector<HTMLButtonElement>(".save-actual")
          ?.addEventListener("click", async event => {
            const button = event.currentTarget as HTMLButtonElement;
            const weekStartDate = row.dataset.weekStart;
            const actual = Number(
              row.querySelector<HTMLInputElement>(".actual")?.value || 0
            );

            if (!weekStartDate || !Number.isFinite(actual) || actual < 0) {
              showMessage("مقدار Actual یا تاریخ هفته معتبر نیست.", true);
              return;
            }

            button.disabled = true;

            try {
              await request("/cashflow/annual-actual", {
                method: "PUT",
                body: JSON.stringify({
                  year: selectedYear,
                  week_start_date: weekStartDate,
                  actual_amount: actual
                })
              });

              showMessage(
                `Cash In واقعی هفته ${row.cells[0].textContent} ذخیره شد.`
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

async function loadMarketing(): Promise<void> {
  const panel = document.querySelector<HTMLDivElement>("#marketing");
  if (!panel) return;

  try {
    const [media, data] = await Promise.all([
      request<Medium[]>("/marketing/media"),
      request<MarketingData>(
        `/marketing/${selectedYear}/${selectedMonth}`
      )
    ]);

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
        <table>
          <thead>
            <tr>
              <th>مدیا</th>
              <th>هفته</th>
              <th>بودجه مصوب</th>
              <th>هزینه واقعی</th>
              <th>مانده</th>
              <th>ذخیره</th>
            </tr>
          </thead>
          <tbody>
            ${media.map(medium =>
              [1, 2, 3, 4].map(week => {
                const item = lookup.get(`${medium.id}-${week}`);

                return `
                  <tr data-medium="${medium.id}" data-week="${week}">
                    <td>${medium.name}</td>
                    <td>${week}</td>
                    <td>
                      <input class="budget" type="number" min="0"
                        value="${item?.approved_budget ?? 0}" />
                    </td>
                    <td>
                      <input class="spend" type="number" min="0"
                        value="${item?.actual_spend ?? 0}" />
                    </td>
                    <td class="remaining">
                      ${money(item?.remaining_budget ?? 0)}
                    </td>
                    <td><button class="save-budget">ذخیره</button></td>
                  </tr>
                `;
              }).join("")
            ).join("")}
          </tbody>
        </table>
      </div>
    `;

    panel.querySelector("#initialize-media")
      ?.addEventListener("click", async () => {
        await request("/marketing/initialize", { method: "POST" });
        loadMarketing();
      });

    panel.querySelector("#add-medium")
      ?.addEventListener("click", addMedium);

    panel.querySelectorAll<HTMLTableRowElement>("tbody tr")
      .forEach(row => {
        const budgetInput = row.querySelector<HTMLInputElement>(".budget")!;
        const spendInput = row.querySelector<HTMLInputElement>(".spend")!;
        const remaining = row.querySelector(".remaining");

        const updateRemaining = () => {
          const value = Number(budgetInput.value) -
            Number(spendInput.value);

          if (remaining) remaining.textContent = money(value);
        };

        budgetInput.addEventListener("input", updateRemaining);
        spendInput.addEventListener("input", updateRemaining);

        row.querySelector(".save-budget")
          ?.addEventListener("click", async () => {
            try {
              await request("/marketing/budget", {
                method: "PUT",
                body: JSON.stringify({
                  year: selectedYear,
                  month: selectedMonth,
                  medium_id: Number(row.dataset.medium),
                  week_number: Number(row.dataset.week),
                  approved_budget: Number(budgetInput.value),
                  actual_spend: Number(spendInput.value)
                })
              });

              showMessage("بودجه تبلیغات ذخیره شد.");
            } catch (error) {
              showMessage(String(error), true);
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

renderLayout();
loadAnnualPlan();
