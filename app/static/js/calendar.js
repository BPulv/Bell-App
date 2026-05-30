// Calendar related functions
let currentMonthOffset = 0;
let enabledDates = new Set();

function generateCalendar() {
    const container = document.getElementById('calendar');
    if (!container) return;

    container.innerHTML = '';
    const today = new Date();
    const todayStr = `${today.getFullYear()}-${String(today.getMonth()+1).padStart(2,'0')}-${String(today.getDate()).padStart(2,'0')}`;
    
    for (let i = -1; i <= 1; i++) {
        const monthStart = new Date(today.getFullYear(), today.getMonth() + i + currentMonthOffset, 1);
        const monthName = monthStart.toLocaleString('default', { month: 'long', year: 'numeric' });
        
        let html = `<div class="bg-white border border-[#d4c9b0] p-4 sm:p-6 rounded-2xl">
            <h3 class="text-center text-lg sm:text-xl mb-3 sm:mb-4 font-semibold text-[#0d2f5b]">${monthName}</h3>
            <div class="grid grid-cols-7 gap-1 text-center text-xs sm:text-sm">`;
        
        ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'].forEach(d => html += `<div class="text-[#6b5f4a] py-1">${d}</div>`);

        const firstDay = monthStart.getDay();
        const daysInMonth = new Date(monthStart.getFullYear(), monthStart.getMonth() + 1, 0).getDate();

        for (let j = 0; j < firstDay; j++) html += '<div></div>';

        for (let d = 1; d <= daysInMonth; d++) {
            const dateStr = `${monthStart.getFullYear()}-${String(monthStart.getMonth()+1).padStart(2,'0')}-${String(d).padStart(2,'0')}`;
            const isEnabled = enabledDates.has(dateStr);
            const isToday = dateStr === todayStr;
            const todayClass = isToday ? 'today' : '';
            html += `<div onclick="toggleDate(this, '${dateStr}')" class="calendar-day ${isEnabled ? 'enabled' : 'disabled'} ${todayClass} text-sm sm:text-base py-1">${d}</div>`;
        }
        html += '</div></div>';
        container.innerHTML += html;
    }
}

function getOrdinal(n) {
    const s = ["th", "st", "nd", "rd"];
    const v = n % 100;
    return s[(v - 20) % 10] || s[v] || s[0];
}

function formatDisplayDate(dateStr) {
    if (!dateStr) return '';
    const [y, m, d] = dateStr.split('-').map(Number);
    const dt = new Date(y, m - 1, d);
    const monthName = dt.toLocaleString('default', { month: 'long' });
    const day = dt.getDate();
    return `${monthName} ${day}${getOrdinal(day)}`;
}

function prevMonth() {
    currentMonthOffset -= 3;
    generateCalendar();
}

function nextMonth() {
    currentMonthOffset += 3;
    generateCalendar();
}

async function toggleDate(element, dateStr) {
    const wasEnabled = element.classList.contains('enabled');

    if (wasEnabled) {
        element.classList.remove('enabled');
        element.classList.add('disabled');
        enabledDates.delete(dateStr);
    } else {
        element.classList.remove('disabled');
        element.classList.add('enabled');
        enabledDates.add(dateStr);
    }

    try {
        await fetch('/toggle-date', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ date: dateStr })
        });
        updateNextBell();
    } catch (e) {
        if (wasEnabled) {
            enabledDates.add(dateStr);
            element.classList.remove('disabled');
            element.classList.add('enabled');
        } else {
            enabledDates.delete(dateStr);
            element.classList.remove('enabled');
            element.classList.add('disabled');
        }
        location.reload();
    }
}

async function updateNextBell() {
    try {
        const res = await fetch('/next-bell');
        const data = await res.json();

        const currentEl = document.getElementById('current-time-text');
        if (currentEl && data.current_display) {
            currentEl.innerHTML = `${data.current_weekday}, <span class="font-mono">${data.current_time}</span>`;
        } else if (currentEl) {
            currentEl.textContent = "—";
        }

        const el = document.getElementById('next-bell-text');
        if (!el) return;

        if (data.message) {
            el.textContent = data.message;
        } else {
            const dateLabel = data.is_today ? "Today" : formatDisplayDate(data.date);
            const timeOnly = data.time.length > 5 ? data.time.substring(0, 5) : data.time;
            
            let soundPart = '';
            const sound = data.sound || '';
            const lowerSound = sound.toLowerCase();
            if (sound && lowerSound !== 'default' && lowerSound !== 'default bell tone') {
                soundPart = ' <span class="text-sm text-[#6b5f4a]">(' + sound + ')</span>';
            }
            
            el.innerHTML = `${dateLabel}, <span class="font-mono">${timeOnly}</span> — ${data.zones}${soundPart}`;
        }
    } catch (e) {
        const currentEl = document.getElementById('current-time-text');
        if (currentEl) currentEl.textContent = "—";
        const el = document.getElementById('next-bell-text');
        if (el) el.textContent = "Unable to load next bell";
    }
}

// Auto-initialize on DOMContentLoaded
document.addEventListener('DOMContentLoaded', function() {
    // Try to get enabled dates from the calendar container's data attribute
    const calendarEl = document.getElementById('calendar');
    if (calendarEl && calendarEl.dataset.enabledDates) {
        try {
            const parsed = JSON.parse(calendarEl.dataset.enabledDates);
            enabledDates = new Set(parsed);
        } catch (e) {
            console.warn('Could not parse enabled dates from data attribute');
        }
    }

    if (typeof generateCalendar === 'function') {
        generateCalendar();
    }

    if (typeof updateNextBell === 'function') {
        updateNextBell();
        setInterval(updateNextBell, 45000);
    }
});