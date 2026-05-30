// Audio control and sending functions
let currentBrowserAudio = null;
let currentPlayingButtonId = null;
let isZoneStreaming = false;

function stopCurrentBrowserAudio() {
    if (currentBrowserAudio) {
        currentBrowserAudio.pause();
        currentBrowserAudio = null;
    }
    if (currentPlayingButtonId) {
        const btn = document.getElementById(currentPlayingButtonId);
        if (btn) {
            btn.innerHTML = btn.innerHTML.replace('■', '▶');
        }
        currentPlayingButtonId = null;
    }
}

function toggleButtonToStop(buttonId, labelHtml) {
    const btn = document.getElementById(buttonId);
    if (btn) {
        btn.innerHTML = labelHtml.replace('▶', '■');
    }
}

function toggleButtonToPlay(buttonId, labelHtml) {
    const btn = document.getElementById(buttonId);
    if (btn) {
        btn.innerHTML = labelHtml.replace('■', '▶');
    }
}

function togglePlaySound() {
    const select = document.getElementById('sound_file_select');
    let sound = select ? select.value : '';
    if (!sound) sound = 'belltone3sec.wav';

    const buttonId = 'btn-play-sound';
    const label = '▶ Play Sound<br><span class="text-[10px] opacity-80">(Original)</span>';

    if (currentPlayingButtonId === buttonId && currentBrowserAudio) {
        stopCurrentBrowserAudio();
        return;
    }

    stopCurrentBrowserAudio();

    currentBrowserAudio = new Audio(`/audio/${sound}`);
    currentPlayingButtonId = buttonId;

    toggleButtonToStop(buttonId, label);

    currentBrowserAudio.onended = () => {
        toggleButtonToPlay(buttonId, label);
        currentBrowserAudio = null;
        currentPlayingButtonId = null;
    };

    currentBrowserAudio.play().catch(err => {
        alert("Unable to play audio: " + err.message);
        toggleButtonToPlay(buttonId, label);
        currentBrowserAudio = null;
        currentPlayingButtonId = null;
    });
}

function togglePlayTransmitted() {
    const soundSelect = document.getElementById('sound_file_select');
    const profileSelect = document.getElementById('encoding_profile');

    let sound = soundSelect ? soundSelect.value : '';
    if (!sound) sound = 'belltone3sec.wav';

    const profile = profileSelect ? profileSelect.value : 'legacy';

    const buttonId = 'btn-play-transmitted';
    const label = '▶ Play as Transmitted<br><span class="text-[10px] opacity-80">(simulated on Valcom horn)</span>';

    if (currentPlayingButtonId === buttonId && currentBrowserAudio) {
        stopCurrentBrowserAudio();
        return;
    }

    stopCurrentBrowserAudio();

    currentBrowserAudio = new Audio(`/preview-transmitted?file=${encodeURIComponent(sound)}&profile=${encodeURIComponent(profile)}`);
    currentPlayingButtonId = buttonId;

    toggleButtonToStop(buttonId, label);

    currentBrowserAudio.onended = () => {
        toggleButtonToPlay(buttonId, label);
        currentBrowserAudio = null;
        currentPlayingButtonId = null;
    };

    currentBrowserAudio.play().catch(err => {
        alert("Unable to play transmitted preview: " + err.message);
        toggleButtonToPlay(buttonId, label);
        currentBrowserAudio = null;
        currentPlayingButtonId = null;
    });
}

async function toggleSendToZone() {
    const buttonId = 'btn-send-zone';
    const btn = document.getElementById(buttonId);

    if (isZoneStreaming) {
        try {
            await fetch('/stop-streams', { method: 'POST' });
        } catch (e) {}
        isZoneStreaming = false;
        if (btn) btn.innerHTML = 'Send to Zone';
        return;
    }

    const form = document.getElementById('send-bell-form');
    const profileSelect = document.getElementById('encoding_profile');

    if (form) {
        let hidden = document.getElementById('send_profile');
        if (!hidden) {
            hidden = document.createElement('input');
            hidden.type = 'hidden';
            hidden.name = 'profile';
            hidden.id = 'send_profile';
            form.appendChild(hidden);
        }
        if (profileSelect) {
            hidden.value = profileSelect.value;
        }

        if (btn) btn.innerHTML = '■ Stop Streaming';
        isZoneStreaming = true;

        form.submit();
    }
}