const sqftInput = document.getElementById('uiSqft');
const sqftRange = document.getElementById('sqftRange');
const estimateBtn = document.getElementById('estimateBtn');
const sampleBtn = document.getElementById('sampleBtn');
const loadingDots = document.getElementById('loadingDots');
const resultBox = document.getElementById('resultBox');
const errorMsg = document.getElementById('errorMsg');
const locationsSelect = document.getElementById('uiLocations');
const locationList = document.getElementById('locationList');
const historyList = document.getElementById('historyList');
const clearHistoryBtn = document.getElementById('clearHistoryBtn');
const apiStatus = document.getElementById('apiStatus');
const locationCount = document.getElementById('locationCount');

let insights = null;

function formatCurrency(value) {
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        maximumFractionDigits: 0
    }).format(value);
}

function titleCase(value) {
    return value.split(' ').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ');
}

function showError(message) {
    errorMsg.textContent = message;
    errorMsg.classList.add('show');
}

function clearError() {
    errorMsg.textContent = '';
    errorMsg.classList.remove('show');
}

function setToggleValue(groupId, value) {
    const group = document.getElementById(groupId);
    group.querySelectorAll('.toggle-btn').forEach(button => {
        button.classList.toggle('active', Number(button.dataset.val) === Number(value));
    });
}

function setupToggle(groupId) {
    const group = document.getElementById(groupId);
    group.querySelectorAll('.toggle-btn').forEach(button => {
        button.addEventListener('click', () => {
            group.querySelectorAll('.toggle-btn').forEach(item => item.classList.remove('active'));
            button.classList.add('active');
        });
    });
}

function getToggleValue(groupId) {
    const button = document.querySelector(`#${groupId} .toggle-btn.active`);
    return button ? Number(button.dataset.val) : null;
}

function renderLocations(items) {
    locationList.innerHTML = items.map((item, index) => `
        <button class="location-row" type="button" data-location="${item.location}">
            <span class="rank">${index + 1}</span>
            <span>${titleCase(item.location)}</span>
            <strong>${item.sample_price.toFixed(2)} L</strong>
        </button>
    `).join('');

    locationList.querySelectorAll('.location-row').forEach(row => {
        row.addEventListener('click', () => {
            locationsSelect.value = row.dataset.location;
            locationsSelect.focus();
        });
    });
}

function renderHistory(items) {
    if (!items.length) {
        historyList.innerHTML = '<p class="empty-state">No estimates yet.</p>';
        return;
    }

    historyList.innerHTML = items.map(item => `
        <article class="history-item">
            <div>
                <strong>${titleCase(item.location)}</strong>
                <span>${item.total_sqft} sq ft &middot; ${item.bhk} BHK &middot; ${item.bath} bath</span>
            </div>
            <div>
                <strong>${item.estimated_price.toFixed(2)} L</strong>
                <span>${formatCurrency(item.monthly_emi)} EMI</span>
            </div>
        </article>
    `).join('');
}

function loadHistory() {
    return fetch('/api/recent_estimates')
        .then(response => response.json())
        .then(data => renderHistory(data.items || []));
}

function loadInsights() {
    return fetch('/api/location_insights')
        .then(response => response.json())
        .then(data => {
            insights = data;
            renderLocations(insights.affordable_locations);
        });
}

function loadLocations() {
    return fetch('/api/get_location_names')
        .then(response => response.json())
        .then(data => {
            data.locations.forEach(location => {
                const option = document.createElement('option');
                option.value = location;
                option.textContent = titleCase(location);
                locationsSelect.appendChild(option);
            });
        });
}

function updateResult(data) {
    document.getElementById('resultTitle').textContent = titleCase(data.input.location);
    document.getElementById('resultPrice').textContent = data.estimated_price.toFixed(2);
    document.getElementById('pricePerSqft').textContent = formatCurrency(data.price_per_sqft);
    document.getElementById('monthlyEmi').textContent = formatCurrency(data.monthly_emi);
    document.getElementById('loanAmount').textContent = formatCurrency(data.loan_amount);
    document.getElementById('downPayment').textContent = formatCurrency(data.down_payment);
    resultBox.classList.add('has-result');
}

function onClickedEstimatePrice() {
    const sqft = Number(sqftInput.value);
    const bhk = getToggleValue('bhkGroup');
    const bath = getToggleValue('bathGroup');
    const location = locationsSelect.value;

    clearError();

    if (!sqft || sqft < 300 || sqft > 10000 || !bhk || !bath || !location) {
        showError('Enter an area between 300 and 10,000 sq ft and choose all fields.');
        return;
    }

    estimateBtn.disabled = true;
    estimateBtn.textContent = 'Calculating...';
    loadingDots.classList.add('show');

    fetch('/api/predict_home_price', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            total_sqft: sqft,
            bhk,
            bath,
            location
        })
    })
        .then(async response => {
            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.message || 'Unable to estimate this property.');
            }
            return data;
        })
        .then(data => {
            updateResult(data);
            return loadHistory();
        })
        .catch(error => showError(error.message))
        .finally(() => {
            estimateBtn.disabled = false;
            estimateBtn.textContent = 'Estimate Price';
            loadingDots.classList.remove('show');
        });
}

function setSampleProperty() {
    sqftInput.value = 1250;
    sqftRange.value = 1250;
    setToggleValue('bhkGroup', 3);
    setToggleValue('bathGroup', 2);
    if (locationsSelect.options.length > 1) {
        locationsSelect.value = 'whitefield';
    }
}

function checkApi() {
    return fetch('/api/health')
        .then(response => response.json())
        .then(data => {
            apiStatus.textContent = `${data.locations_loaded} locations live`;
            if (locationCount) {
                locationCount.textContent = data.locations_loaded;
            }
            apiStatus.classList.add('online');
        })
        .catch(() => {
            apiStatus.textContent = 'API offline';
            if (locationCount) {
                locationCount.textContent = '--';
            }
            apiStatus.classList.add('offline');
        });
}

sqftInput.addEventListener('input', () => {
    sqftRange.value = sqftInput.value;
});

sqftRange.addEventListener('input', () => {
    sqftInput.value = sqftRange.value;
});

document.querySelectorAll('.tab-btn').forEach(button => {
    button.addEventListener('click', () => {
        document.querySelectorAll('.tab-btn').forEach(tab => tab.classList.remove('active'));
        button.classList.add('active');
        const key = button.dataset.tab === 'premium' ? 'premium_locations' : 'affordable_locations';
        renderLocations(insights ? insights[key] : []);
    });
});

clearHistoryBtn.addEventListener('click', () => {
    fetch('/api/recent_estimates', { method: 'DELETE' })
        .then(() => loadHistory());
});

setupToggle('bhkGroup');
setupToggle('bathGroup');
estimateBtn.addEventListener('click', onClickedEstimatePrice);
sampleBtn.addEventListener('click', setSampleProperty);

document.querySelectorAll('.nav-links a, .nav-cta, .primary-link, .secondary-link').forEach(link => {
    link.addEventListener('click', event => {
        const target = document.querySelector(link.getAttribute('href'));
        if (!target) {
            return;
        }
        event.preventDefault();
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
});

window.addEventListener('load', () => {
    Promise.all([checkApi(), loadLocations(), loadInsights(), loadHistory()])
        .catch(() => showError('Some dashboard data could not be loaded.'));
});
