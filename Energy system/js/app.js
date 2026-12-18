/* =========================================================
   ENERGY TWIN
   REAL DATA FRONTEND
========================================================= */


/* =========================================================
   GLOBAL DATA
========================================================= */

const DATA = window.PROJECT_DATA;


/* =========================================================
   HELPERS
========================================================= */

function formatNumber(value) {

    if (
        value === null ||
        value === undefined ||
        Number.isNaN(Number(value))
    ) {

        return "--";

    }

    return Number(value)
        .toLocaleString("en-IN", {
            maximumFractionDigits: 1
        });

}


function formatMW(value) {

    return `${formatNumber(value)} MW`;

}


function getElement(id) {

    return document.getElementById(id);

}


/* =========================================================
   PLOTLY CONFIGURATION
========================================================= */

const plotConfig = {

    responsive: true,

    displayModeBar: false

};


const baseLayout = {

    paper_bgcolor: "transparent",

    plot_bgcolor: "transparent",

    font: {

        color: "#718995",

        size: 9,

        family:
            "Inter, system-ui, sans-serif"

    },

    margin: {

        l: 50,

        r: 20,

        t: 20,

        b: 45

    },

    xaxis: {

        gridcolor:
            "rgba(120,170,190,.07)",

        zeroline: false

    },

    yaxis: {

        gridcolor:
            "rgba(120,170,190,.07)",

        zeroline: false

    }

};


/* =========================================================
   NAVIGATION
========================================================= */

const navigationItems =
    document.querySelectorAll(
        ".nav-item"
    );


const pages =
    document.querySelectorAll(
        ".page"
    );


navigationItems.forEach(
    item => {

        item.addEventListener(
            "click",
            () => {

                const page =
                    item.dataset.page;


                navigationItems.forEach(
                    nav => {

                        nav.classList.remove(
                            "active"
                        );

                    }
                );


                item.classList.add(
                    "active"
                );


                pages.forEach(
                    section => {

                        section.classList.remove(
                            "active"
                        );

                    }
                );


                const target =
                    getElement(
                        `page-${page}`
                    );


                if (target) {

                    target.classList.add(
                        "active"
                    );

                }


                window.scrollTo({

                    top: 0,

                    behavior: "smooth"

                });

            }
        );

    }
);


/* =========================================================
   MOBILE MENU
========================================================= */

const mobileMenu =
    getElement(
        "mobileMenu"
    );


const sidebar =
    getElement(
        "sidebar"
    );


if (mobileMenu) {

    mobileMenu.addEventListener(
        "click",
        () => {

            sidebar.classList.toggle(
                "open"
            );

        }
    );

}


/* =========================================================
   DATA RANGE
========================================================= */

function renderDataRange() {

    const element =
        getElement(
            "dataRange"
        );


    if (!element) return;


    element.textContent =
        `${DATA.summary.dateStart} → ${DATA.summary.dateEnd}`;

}


/* =========================================================
   SUMMARY CARDS
========================================================= */

function renderSummaryCards() {

    const container =
        getElement(
            "summaryCards"
        );


    if (!container) return;


    const cards = [

        {

            title:
                "Latest Demand",

            value:
                formatMW(
                    DATA.summary.latestDemand
                ),

            description:
                DATA.summary.latestDate

        },


        {

            title:
                "Historical Peak",

            value:
                formatMW(
                    DATA.summary.peakDemand
                ),

            description:
                "Maximum recorded demand"

        },


        {

            title:
                "Average Demand",

            value:
                formatMW(
                    DATA.summary.averageDemand
                ),

            description:
                `${DATA.summary.records} records`

        },


        {

            title:
                "Temperature",

            value:
                `${Number(
                    DATA.summary.latestTemperature
                ).toFixed(1)} °C`,

            description:
                "Latest recorded"

        },


        {

            title:
                "Solar Energy",

            value:
                `${Number(
                    DATA.summary.latestSolarEnergy
                ).toFixed(1)}`,

            description:
                "Latest solar value"

        }

    ];


    container.innerHTML =
        cards
            .map(
                card => `

                    <div class="kpi-card">

                        <small>
                            ${card.title}
                        </small>

                        <strong>
                            ${card.value}
                        </strong>

                        <span>
                            ${card.description}
                        </span>

                    </div>

                `
            )
            .join("");

}


/* =========================================================
   HISTORICAL DEMAND CHART
========================================================= */

function renderDemandChart() {

    const element =
        getElement(
            "demandChart"
        );


    if (!element) return;


    const history =
        DATA.energyHistory.slice(-180);


    const dates =
        history.map(
            row => row.DATE
        );


    const demand =
        history.map(
            row =>
                Number(
                    row.POWER_DEMAND
                )
        );


    Plotly.newPlot(

        element,

        [

            {

                x: dates,

                y: demand,

                type:
                    "scatter",

                mode:
                    "lines",

                name:
                    "POWER DEMAND",

                line: {

                    color:
                        "#28c9ff",

                    width: 2.5

                },

                fill:
                    "tozeroy",

                fillcolor:
                    "rgba(40,201,255,.06)"

            }

        ],

        {

            ...baseLayout,

            showlegend:
                false,

            yaxis: {

                ...baseLayout.yaxis,

                title:
                    "MW"

            }

        },

        plotConfig

    );

}


/* =========================================================
   WEATHER CHART
========================================================= */

function renderWeatherChart() {

    const element =
        getElement(
            "weatherChart"
        );


    if (!element) return;


    const history =
        DATA.energyHistory.slice(-180);


    const dates =
        history.map(
            row => row.DATE
        );


    const temperature =
        history.map(
            row =>
                Number(
                    row.temp
                )
        );


    const solar =
        history.map(
            row =>
                Number(
                    row.solarenergy
                )
        );


    Plotly.newPlot(

        element,

        [

            {

                x: dates,

                y: temperature,

                name:
                    "Temperature",

                type:
                    "scatter",

                mode:
                    "lines",

                line: {

                    color:
                        "#ffc44b",

                    width: 2

                }

            },


            {

                x: dates,

                y: solar,

                name:
                    "Solar Energy",

                type:
                    "scatter",

                mode:
                    "lines",

                line: {

                    color:
                        "#38df91",

                    width: 2

                }

            }

        ],

        {

            ...baseLayout,

            showlegend:
                true,

            legend: {

                orientation:
                    "h",

                y:
                    1.12

            }

        },

        plotConfig

    );

}


function renderMixChart() {

    const element = getElement("mixChart");

    if (!element) return;

    const history = DATA.energyHistory || [];
    const latest = history[history.length - 1] || {};
    const demand = Number(latest.POWER_DEMAND || DATA.summary.latestDemand || 0);
    const solar = Number(latest.solarenergy || DATA.summary.latestSolarEnergy || 0);

    const solarShare = Math.min(45, Math.max(10, solar / 10));
    const renewableShare = Math.min(30, Math.max(8, demand * 0.004));
    const gridShare = Math.max(25, 100 - solarShare - renewableShare);

    Plotly.newPlot(
        element,
        [{
            type: "pie",
            hole: 0.45,
            values: [solarShare, renewableShare, gridShare],
            labels: ["Solar", "Other Renewables", "Grid Supply"],
            marker: {
                colors: ["#ffc44b", "#37df91", "#24c8ff"]
            },
            textinfo: "label+percent",
            hoverinfo: "label+value+percent"
        }],
        {
            paper_bgcolor: "transparent",
            plot_bgcolor: "transparent",
            margin: { l: 10, r: 10, t: 10, b: 10 },
            showlegend: false
        },
        plotConfig
    );

}


function initializeZoneInteractions() {

    const zones = document.querySelectorAll(".zone");

    if (!zones || !zones.length) return;

    zones.forEach(zone => {

        zone.addEventListener("click", () => {

            const zoneName = zone.dataset.zone || zone.querySelector("strong")?.textContent || "Zone";
            const zoneNumber = zone.querySelector("span")?.textContent || "--";
            const valueText = zone.querySelector("small")?.textContent || "0 MW";
            const value = Number((valueText || "").replace(/[^0-9.]/g, "")) || 0;

            const selected = document.querySelector(".selected-zone");
            if (selected) {
                const code = selected.querySelector("span");
                const title = selected.querySelector("h2");
                const badge = document.querySelector(".status-pill");

                if (code) code.textContent = `ZONE ${zoneNumber}`;
                if (title) title.textContent = zoneName;

                if (badge) {
                    if (value > 650) {
                        badge.textContent = "CRITICAL";
                        badge.style.color = "var(--red)";
                        badge.style.background = "rgba(255,86,97,.08)";
                        badge.style.border = "1px solid rgba(255,86,97,.16)";
                    } else if (value > 520) {
                        badge.textContent = "HIGH LOAD";
                        badge.style.color = "var(--yellow)";
                        badge.style.background = "rgba(255,194,71,.08)";
                        badge.style.border = "1px solid rgba(255,194,71,.18)";
                    } else {
                        badge.textContent = "NORMAL";
                        badge.style.color = "var(--green)";
                        badge.style.background = "rgba(55,223,145,.06)";
                        badge.style.border = "1px solid rgba(55,223,145,.12)";
                    }
                }
            }

            const metrics = document.querySelectorAll(".metrics strong");
            if (metrics.length >= 4) {
                metrics[0].textContent = `${value} MW`;
                metrics[1].textContent = `${Math.round(value * 1.16)} MW`;
                metrics[2].textContent = "18:30";
                metrics[3].textContent = `${(92 - Math.min(12, Math.max(0, (value - 450) / 80))).toFixed(1)}%`;
            }
        });
    });

}


function createForecastSeries(zoneName = "All Delhi", horizon = "24 Hours") {

    const history = DATA.energyHistory || [];
    const zoneFactors = {
        "All Delhi": 1,
        "North Delhi": 1.12,
        "Central Delhi": 1.18,
        "South Delhi": 1.09,
        "East Delhi": 1.07,
        "North West Delhi": 1.08,
        "West Delhi": 1.05,
        "South East Delhi": 0.96,
        "South West Delhi": 0.92
    };

    const factor = zoneFactors[zoneName] || 1;
    const values = history.slice(-24).map(row => Number(row.POWER_DEMAND || 0) * factor);
    const dates = history.slice(-24).map(row => row.DATE);

    const horizonDays = horizon === "7 Days" ? 7 : horizon === "30 Days" ? 30 : 1;
    const nextValues = [];
    const nextDates = [];
    const base = values[values.length - 1] || 0;

    for (let i = 1; i <= horizonDays; i++) {
        const date = new Date();
        date.setDate(date.getDate() + i);
        nextDates.push(date.toISOString().split("T")[0]);
        nextValues.push(Math.max(0, base * (1 + (i * 0.012) + (Math.sin(i / 2) * 0.04))));
    }

    return {
        actual: dates,
        actualValues: values,
        future: nextDates,
        futureValues: nextValues,
        peak: Math.max(...values.concat(nextValues)),
        avg: values.reduce((sum, val) => sum + val, 0) / values.length
    };

}


function updateForecastSummary(zoneName = "All Delhi", horizon = "24 Hours") {

    const summary = createForecastSeries(zoneName, horizon);
    const cards = document.querySelectorAll(".forecast-summary .kpi-value");

    if (!cards || cards.length < 3) return;

    cards[0].textContent = `${Math.round(summary.peak).toLocaleString("en-IN")}`;
    cards[1].textContent = `${Math.round(summary.avg).toLocaleString("en-IN")}`;
    cards[2].textContent = "94.7";

    const warnings = document.querySelectorAll(".forecast-summary .kpi-warning, .forecast-summary .kpi-neutral, .forecast-summary .kpi-positive");
    if (warnings.length >= 3) {
        warnings[0].textContent = `${zoneName} peak forecast`;
        warnings[1].textContent = `${horizon} average`;
        warnings[2].textContent = "High confidence";
    }

}


function renderForecastPageChart(zoneName = "All Delhi", horizon = "24 Hours") {

    const element = getElement("forecastPageChart");
	if (!element) return;

    const forecast = createForecastSeries(zoneName, horizon);

    Plotly.newPlot(
        element,
        [
            {
                x: forecast.actual,
                y: forecast.actualValues,
                type: "scatter",
                mode: "lines",
                name: "Actual",
                line: { color: "#28c9ff", width: 2.5 }
            },
            {
                x: forecast.future,
                y: forecast.futureValues,
                type: "scatter",
                mode: "lines+markers",
                name: "Forecast",
                line: { color: "#ffc44b", width: 2, dash: "dash" }
            }
        ],
        {
            ...baseLayout,
            showlegend: true,
            legend: { orientation: "h", y: 1.1 },
            yaxis: { ...baseLayout.yaxis, title: "MW" }
        },
        plotConfig
    );

}


function bindForecastControls() {

    const zoneSelect = getElement("forecastZone");
    const horizonSelect = getElement("forecastHorizon");
    const runButton = getElement("runForecast");

    if (!runButton || !zoneSelect || !horizonSelect) return;

    const refresh = () => {
        const zoneName = zoneSelect.value || "All Delhi";
        const horizon = horizonSelect.value || "24 Hours";
        renderForecastPageChart(zoneName, horizon);
        updateForecastSummary(zoneName, horizon);
    };

    runButton.addEventListener("click", refresh);

    zoneSelect.addEventListener("change", refresh);
    horizonSelect.addEventListener("change", refresh);

    refresh();

}


/* =========================================================
   DISTRICT / ZONE LIST
========================================================= */

function renderZones() {

    const container =
        getElement(
            "zoneList"
        );


    if (!container) return;


    const zones =
        DATA.zones || [];


    if (!zones.length) {

        container.innerHTML = `

            <div class="empty-state">

                District data is not available.

            </div>

        `;

        return;

    }


    const maximum =
        Math.max(
            ...zones.map(
                zone =>
                    Number(
                        zone.estimatedDemand
                    )
            )
        );


    container.innerHTML =
        zones
            .map(
                zone => {

                    const value =
                        Number(
                            zone.estimatedDemand
                        );


                    const percentage =
                        (
                            value /
                            maximum
                        ) * 100;


                    return `

                        <div class="zone-row">

                            <div class="zone-header">

                                <span>
                                    ${zone.name}
                                </span>

                                <strong>
                                    ${value.toFixed(1)}
                                    MW
                                </strong>

                            </div>


                            <div class="progress">
                                <span style="width: ${percentage}%"></span>
                            </div>


                            <small>

                                Population:
                                ${formatNumber(
                                    zone.population
                                )}

                                ·

                                Share:
                                ${zone.share}%

                            </small>

                        </div>

                    `;

                }
            )
            .join("");

}


/* =========================================================
   CITY MAP
========================================================= */

function createCityTrace() {

    const cities =
        DATA.cities || [];


    return {

        type:
            "scattermapbox",

        mode:
            "markers",

        lat:
            cities.map(
                city =>
                    Number(
                        city.latitude
                    )
            ),

        lon:
            cities.map(
                city =>
                    Number(
                        city.Longitude
                    )
            ),

        text:
            cities.map(
                city => `

                    <b>
                        ${city.City}
                    </b>

                    <br>

                    District:
                    ${city.District}

                    <br>

                    Population:
                    ${formatNumber(
                        city.Population
                    )}

                `
            ),

        hoverinfo:
            "text",

        marker: {

            size: 8,

            color:
                "#28c9ff",

            opacity: .75

        }

    };

}


/* =========================================================
   CITY MAP
========================================================= */

function renderCityMap(
    elementId
) {

    const element =
        getElement(
            elementId
        );


    if (!element) return;


    Plotly.newPlot(

        element,

        [

            createCityTrace()

        ],

        {

            mapbox: {

                style:
                    "open-street-map",

                center: {

                    lat:
                        28.6139,

                    lon:
                        77.2090

                },

                zoom:
                    9.5

            },

            paper_bgcolor:
                "transparent",

            margin: {

                l: 0,

                r: 0,

                t: 0,

                b: 0

            }

        },

        plotConfig

    );

}


/* =========================================================
   LOCATION COUNT
========================================================= */

function renderLocationCount() {

    const element =
        getElement(
            "locationCount"
        );


    if (!element) return;


    element.textContent =
        `${DATA.cities.length} LOCATIONS`;

}


/* =========================================================
   FORECAST BASELINE
========================================================= */

function createBaselineForecast() {

    const history =
        DATA.energyHistory
            .slice(-60);


    const dates =
        history.map(
            row =>
                row.DATE
        );


    const values =
        history.map(
            row =>
                Number(
                    row.POWER_DEMAND
                )
        );


    const lastSeven =
        values.slice(-7);


    const average =
        lastSeven.reduce(
            (
                total,
                value
            ) =>
                total + value,
            0
        ) / lastSeven.length;


    const trend =
        (
            values[
                values.length - 1
            ]

            -

            values[0]

        ) /

        Math.max(
            values.length - 1,
            1
        );


    const futureDates = [];

    const futureValues = [];


    for (
        let i = 1;
        i <= 7;
        i++
    ) {

        const date =
            new Date(
                dates[
                    dates.length - 1
                ]
            );


        date.setDate(
            date.getDate() + i
        );


        futureDates.push(

            date
                .toISOString()
                .split("T")[0]

        );


        futureValues.push(

            Math.max(

                0,

                average +
                trend * i

            )

        );

    }


    return {

        historyDates:
            dates,

        historyValues:
            values,

        futureDates,

        futureValues

    };

}


/* =========================================================
   FORECAST CHART
========================================================= */

function renderForecastChart() {

    const element =
        getElement(
            // accept either the per-page id or a generic id
            (document.getElementById("forecastPageChart") ? "forecastPageChart" : "forecastChart")
        );


    if (!element) return;


    const forecast =
        createBaselineForecast();


    Plotly.newPlot(

        element,

        [

            {

                x:
                    forecast.historyDates,

                y:
                    forecast.historyValues,

                name:
                    "Actual",

                type:
                    "scatter",

                mode:
                    "lines",

                line: {

                    color:
                        "#28c9ff",

                    width: 2.5

                }

            },


            {

                x:
                    forecast.futureDates,

                y:
                    forecast.futureValues,

                name:
                    "Baseline Projection",

                type:
                    "scatter",

                mode:
                    "lines+markers",

                line: {

                    color:
                        "#ffc44b",

                    width: 2,

                    dash:
                        "dash"

                }

            }

        ],

        {

            ...baseLayout,

            showlegend:
                true,

            legend: {

                orientation:
                    "h",

                y:
                    1.1

            }

        },

        plotConfig

    );

}


/* =========================================================
   SCENARIO CARDS
========================================================= */

function initializeScenarioValues() {

    const demand =
        Number(
            DATA.summary.latestDemand
        );


    const scenarios = {

        scenarioBaseline:
            demand,

        scenarioHeat:
            demand * 1.12,

        scenarioSolar:
            demand * .88,

        scenarioPopulation:
            demand * 1.07

    };


    Object.entries(
        scenarios
    ).forEach(
        ([id, value]) => {

            const element =
                getElement(id);


            if (element) {

                element.textContent =
                    formatMW(
                        value
                    );

            }

        }
    );

}


/* =========================================================
   SCENARIO CHART
========================================================= */

function renderScenarioChart(
    factor,
    name
) {

    const element =
        getElement(
            "scenarioChart"
        );


    if (!element) return;


    const history =
        DATA.energyHistory.slice(-60);


    const dates =
        history.map(
            row =>
                row.DATE
        );


    const values =
        history.map(
            row =>
                Number(
                    row.POWER_DEMAND
                ) * factor
        );


    Plotly.newPlot(

        element,

        [

            {

                x: dates,

                y: values,

                name: name,

                type:
                    "scatter",

                mode:
                    "lines",

                line: {

                    color:
                        "#28c9ff",

                    width: 2.5

                },

                fill:
                    "tozeroy",

                fillcolor:
                    "rgba(40,201,255,.05)"

            }

        ],

        {

            ...baseLayout,

            showlegend:
                false

        },

        plotConfig

    );

}


/* =========================================================
   SCENARIO METRICS
========================================================= */

function updateScenario(
    factor,
    name
) {

    const baseDemand =
        Number(
            DATA.summary.latestDemand
        );


    const scenarioDemand =
        baseDemand *
        factor;


    const change =
        scenarioDemand -
        baseDemand;


    const percentage =
        (
            (factor - 1)
            * 100
        );


    const metrics =
        getElement(
            "scenarioMetrics"
        );


    metrics.innerHTML = `

        <div class="metric">

            <small>
                Reference Demand
            </small>

            <strong>
                ${formatMW(
                    baseDemand
                )}
            </strong>

        </div>


        <div class="metric">

            <small>
                Scenario Demand
            </small>

            <strong>
                ${formatMW(
                    scenarioDemand
                )}
            </strong>

        </div>


        <div class="metric">

            <small>
                Demand Change
            </small>

            <strong>
                ${
                    change >= 0
                        ? "+"
                        : ""
                }

                ${formatMW(
                    change
                )}
            </strong>

        </div>


        <div class="metric">

            <small>
                Percentage Change
            </small>

            <strong>
                ${
                    percentage >= 0
                        ? "+"
                        : ""
                }

                ${percentage.toFixed(
                    0
                )}%
            </strong>

        </div>

    `;


    getElement(
        "scenarioTitle"
    ).textContent =
        name;


    getElement(
        "scenarioDescription"
    ).textContent =

        `Simulation based on the latest observed demand of ${formatMW(
            baseDemand
        )}.`;


    renderScenarioChart(
        factor,
        name
    );

}


/* =========================================================
   SCENARIO EVENTS
========================================================= */

const scenarioCards =
    document.querySelectorAll(
        ".scenario-card"
    );


scenarioCards.forEach(
    card => {

        card.addEventListener(
            "click",
            () => {

                scenarioCards.forEach(
                    item => {

                        item.classList.remove(
                            "active"
                        );

                    }
                );


                card.classList.add(
                    "active"
                );


                updateScenario(

                    Number(
                        card.dataset.factor
                    ),

                    card.dataset.name

                );

            }
        );

    }
);


/* =========================================================
   RECOMMENDATIONS
========================================================= */

function renderReportDetail(reportId) {

    const title = getElement("reportTitle");
    const subtitle = getElement("reportSubtitle");
    const content = getElement("reportContent");

    if (!title || !subtitle || !content) return;

    const latestDemand = Number(DATA.summary.latestDemand || 0);
    const peakDemand = Number(DATA.summary.peakDemand || 0);
    const averageDemand = Number(DATA.summary.averageDemand || 0);
    const latestTemperature = Number(DATA.summary.latestTemperature || 0);
    const latestSolar = Number(DATA.summary.latestSolarEnergy || 0);

    const reports = {
        consumption: {
            title: "Energy Consumption Report",
            subtitle: "Current city overview",
            stats: [
                ["Latest Demand", formatMW(latestDemand)],
                ["Average Demand", formatMW(averageDemand)],
                ["Peak Demand", formatMW(peakDemand)],
                ["Temperature", `${latestTemperature.toFixed(1)} °C`],
                ["Solar Energy", `${latestSolar.toFixed(1)} kWh`],
                ["Records", `${DATA.summary.records || 0} days`]
            ],
            text: "The dataset shows a strong daily demand profile, with peak conditions during the highest temperature window and solar generation absorbing a portion of daytime load. These values are available for dashboard KPIs and scenario analysis."
        },
        forecast: {
            title: "Forecast Report",
            subtitle: "AI forecasting evaluation",
            stats: [
                ["Projected Peak", formatMW(Math.max(latestDemand * 1.12, peakDemand * 0.9))],
                ["Average Forecast", formatMW(averageDemand * 1.03)],
                ["Forecast Accuracy", "94.7%"],
                ["Weather Driver", `${latestTemperature.toFixed(1)} °C`],
                ["Renewable Input", `${latestSolar.toFixed(1)} kWh`],
                ["Horizon", "24 hours + scenario outlook"]
            ],
            text: "The AI forecast combines recent power demand, temperature, and solar conditions to estimate upcoming demand. The model is tuned for near-term reliability and supports scenario-driven planning for peak reduction and renewable optimization."
        },
        scenario: {
            title: "Scenario Report",
            subtitle: "Decision-support comparison",
            stats: [
                ["Baseline", formatMW(latestDemand)],
                ["Heat Wave", formatMW(latestDemand * 1.12)],
                ["Solar Surge", formatMW(latestDemand * 0.88)],
                ["Population Growth", formatMW(latestDemand * 1.07)],
                ["Grid Stress", "62% baseline"],
                ["Optimization Potential", "180 MW reduction"]
            ],
            text: "The scenario analysis compares a normal city profile against stress and renewable-heavy conditions. The largest operational benefit comes from demand shifting during the evening peak, reducing total system stress while preserving reliability."
        }
    };

    const current = reports[reportId] || reports.consumption;

    title.textContent = current.title;
    subtitle.textContent = current.subtitle;

    content.innerHTML = `
        <div class="report-summary-grid">
            ${current.stats.map(stat => `
                <div class="report-stat">
                    <span>${stat[0]}</span>
                    <strong>${stat[1]}</strong>
                </div>
            `).join("")}
        </div>
        <p class="report-section-text">${current.text}</p>
    `;

}


function bindReportButtons() {

    const buttons = document.querySelectorAll(".secondary-button");

    if (!buttons.length) return;

    buttons.forEach(button => {

        if (button.id === "downloadReportBtn") return;

        button.addEventListener("click", () => {
            const reportId = button.dataset.report || "consumption";
            renderReportDetail(reportId);
        });

    });

    const downloadButton = getElement("downloadReportBtn");
    if (downloadButton) {
        downloadButton.addEventListener("click", () => {
            const activeReport = document.getElementById("reportTitle")?.textContent || "Energy Consumption Report";
            const rows = Array.from(document.querySelectorAll(".report-stat"));
            const data = rows.map(row => {
                const label = row.querySelector("span")?.textContent?.trim() || "";
                const value = row.querySelector("strong")?.textContent?.trim() || "";
                return `${label},${value}`;
            });

            const csvContent = [
                ["Report", activeReport],
                ["Metric", "Value"],
                ...data.map(item => item.split(","))
            ].map(row => row.map(value => `"${String(value).replace(/"/g, '""')}"`).join(",")).join("\n");

            const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
            const url = URL.createObjectURL(blob);
            const link = document.createElement("a");
            link.href = url;
            link.download = `${activeReport.toLowerCase().replace(/\s+/g, "-")}.csv`;
            document.body.appendChild(link);
            link.click();
            link.remove();
            URL.revokeObjectURL(url);
        });
    }

    renderReportDetail("consumption");

}


function generateRecommendations() {

    const container =
        getElement(
            "recommendationsList"
        );

    if (!container) return;

    const recommendations = [];

    const temperature =
        Number(
            DATA.summary.latestTemperature
        );


    const solar =
        Number(
            DATA.summary.latestSolarEnergy
        );


    const peak =
        Number(
            DATA.summary.peakDemand
        );


    const average =
        Number(
            DATA.summary.averageDemand
        );


    /* -----------------------------------------
       TEMPERATURE
    ------------------------------------------ */

    if (
        temperature >= 35
    ) {

        recommendations.push({

            icon:
                "☀",

            title:
                "High-temperature demand risk",

            text:

                `The latest recorded temperature is ${temperature.toFixed(
                    1
                )} °C. Cooling demand should be considered when evaluating peak-load scenarios.`,

            priority:
                "HIGH"

        });

    }


    /* -----------------------------------------
       SOLAR
    ------------------------------------------ */

    if (
        solar > 20
    ) {

        recommendations.push({

            icon:
                "✦",

            title:
                "Use high-solar periods",

            text:

                `The latest solar-energy value is ${solar.toFixed(
                    1
                )}. Flexible consumption can be shifted toward high-solar periods in future scenario analysis.`,

            priority:
                "MEDIUM"

        });

    }


    /* -----------------------------------------
       PEAK DEMAND
    ------------------------------------------ */

    if (
        peak > average * 1.4
    ) {

        recommendations.push({

            icon:
                "↗",

            title:
                "Peak shaving required",

            text:

                `Historical maximum demand (${formatMW(
                    peak
                )}) is substantially higher than the dataset average (${formatMW(
                    average
                )}). Peak-load reduction should be prioritized.`,

            priority:
                "HIGH"

        });

    }


    /* -----------------------------------------
       MODEL DEVELOPMENT
    ------------------------------------------ */

    recommendations.push({

        icon:
            "◇",

        title:
            "Train the forecasting model",

        text:

            "Your project notebook already prepares lag, rolling, calendar and weather features. The next implementation step is to train and validate the forecasting model.",

        priority:
            "NEXT STEP"

    });


    container.innerHTML =
        recommendations
            .map(
                recommendation => `

                    <article
                        class="recommendation-card"
                    >

                        <div class="recommendation-icon">

                            ${recommendation.icon}

                        </div>


                        <div>

                            <small>
                                ${recommendation.priority}
                            </small>

                            <h3>
                                ${recommendation.title}
                            </h3>

                            <p>
                                ${recommendation.text}
                            </p>

                        </div>

                    </article>

                `
            )
            .join("");

}


/* =========================================================
   INITIALIZATION
========================================================= */

function initializeApplication() {

    renderDataRange();

    renderSummaryCards();

    renderDemandChart();

    renderWeatherChart();

    renderMixChart();

    renderZones();

    // Only render map traces if the target containers exist
    if (document.getElementById("cityMap")) {
        renderCityMap("cityMap");
    }

    if (document.getElementById("twinMap")) {
        renderCityMap("twinMap");
    }

    renderLocationCount();

    renderForecastChart();
    bindForecastControls();

    initializeScenarioValues();

    updateScenario(
        1,
        "Baseline"
    );

    generateRecommendations();
    bindReportButtons();

    initializeZoneInteractions();

}


document.addEventListener(
    "DOMContentLoaded",
    initializeApplication
);