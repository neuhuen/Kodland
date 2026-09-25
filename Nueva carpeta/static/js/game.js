const welcomeView = document.querySelector('#welcome-view');
const levelsView = document.querySelector('#levels-view');
const roundView = document.querySelector('#round-view');
const startButton = document.querySelector('#start-button');
const roundWord = document.querySelector('#round-title');
const roundStatus = document.querySelector('#round-status');
const countdown = document.querySelector('#countdown');
const resultBox = document.querySelector('#result');
const roundActions = document.querySelector('#round-actions');
const levelChip = document.querySelector('#level-chip');
const pageError = document.querySelector('#page-error');

const levelNames = { facil: 'Fácil', medio: 'Medio', dificil: 'Difícil' };
const wait = (milliseconds) => new Promise((resolve) => setTimeout(resolve, milliseconds));
let selectedLevel = '';
let selectedWord = '';

function showView(view) {
    welcomeView.hidden = view !== welcomeView;
    levelsView.hidden = view !== levelsView;
    roundView.hidden = view !== roundView;
    pageError.hidden = true;
}

function showError(message) {
    pageError.textContent = message;
    pageError.hidden = false;
}

function encodeWav(samples, sampleRate) {
    const length = samples.length;
    const bytes = new ArrayBuffer(44 + length * 2);
    const view = new DataView(bytes);
    const writeText = (offset, value) => [...value].forEach((character, index) => view.setUint8(offset + index, character.charCodeAt(0)));

    writeText(0, 'RIFF');
    view.setUint32(4, 36 + length * 2, true);
    writeText(8, 'WAVE');
    writeText(12, 'fmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 1, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    writeText(36, 'data');
    view.setUint32(40, length * 2, true);

    for (let index = 0; index < length; index += 1) {
        let sample = samples[index];
        sample = Math.max(-1, Math.min(1, sample));
        view.setInt16(44 + index * 2, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true);
    }
    return new Blob([bytes], { type: 'audio/wav' });
}

async function blobToBase64(blob) {
    const bytes = new Uint8Array(await blob.arrayBuffer());
    let binary = '';
    for (let offset = 0; offset < bytes.length; offset += 0x8000) {
        binary += String.fromCharCode(...bytes.subarray(offset, offset + 0x8000));
    }
    return btoa(binary);
}

async function captureVoice(stream) {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    const audioContext = new AudioContextClass();
    const source = audioContext.createMediaStreamSource(stream);
    const processor = audioContext.createScriptProcessor(4096, source.channelCount, 1);
    const silentOutput = audioContext.createGain();
    const chunks = [];
    processor.onaudioprocess = (event) => {
        const input = event.inputBuffer;
        const samples = new Float32Array(input.length);
        for (let channel = 0; channel < input.numberOfChannels; channel += 1) {
            const channelData = input.getChannelData(channel);
            for (let index = 0; index < input.length; index += 1) {
                samples[index] += channelData[index] / input.numberOfChannels;
            }
        }
        chunks.push(samples);
    };
    silentOutput.gain.value = 0;
    source.connect(processor);
    processor.connect(silentOutput);
    silentOutput.connect(audioContext.destination);

    try {
        await audioContext.resume();
        countdown.classList.add('is-recording');
        for (let seconds = 5; seconds > 0; seconds -= 1) {
            roundStatus.textContent = '¡Grabando! Di la palabra en inglés';
            countdown.textContent = seconds;
            await wait(1000);
        }
        const sampleCount = chunks.reduce((count, chunk) => count + chunk.length, 0);
        const samples = new Float32Array(sampleCount);
        let offset = 0;
        for (const chunk of chunks) {
            samples.set(chunk, offset);
            offset += chunk.length;
        }
        return await blobToBase64(encodeWav(samples, audioContext.sampleRate));
    } finally {
        source.disconnect();
        processor.disconnect();
        silentOutput.disconnect();
        stream.getTracks().forEach((track) => track.stop());
        await audioContext.close();
    }
}

async function playRound() {
    pageError.hidden = true;
    resultBox.hidden = true;
    roundActions.hidden = true;
    countdown.hidden = false;
    countdown.classList.remove('is-recording');
    try {
        if (!navigator.mediaDevices?.getUserMedia || !(window.AudioContext || window.webkitAudioContext)) {
            throw new Error('Tu navegador no puede grabar audio. Prueba con Chrome o Edge.');
        }

        roundStatus.textContent = 'Preparando el micrófono...';
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        for (let seconds = 3; seconds > 0; seconds -= 1) {
            roundStatus.textContent = seconds === 3 ? '¡Prepara tu voz!' : '¡Ya casi!';
            countdown.textContent = seconds;
            await wait(850);
        }

        const audio = await captureVoice(stream);
        roundStatus.textContent = 'Escuchando tu respuesta...';
        countdown.hidden = true;
        const response = await fetch('/api/check', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ audio, level: selectedLevel, word: selectedWord }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'No se pudo comprobar la respuesta.');

        resultBox.classList.toggle('is-wrong', !data.correct);
        resultBox.textContent = data.correct
            ? `¡Muy bien! Dijiste “${data.spoken}” y significa “${data.translated}”. ¡Eres un campeón! ⭐`
            : `Dijiste “${data.spoken}”, que significa “${data.translated}”. La palabra era “${data.word}”. ¡Inténtalo otra vez!`;
        resultBox.hidden = false;
        roundStatus.textContent = data.correct ? '¡Respuesta correcta!' : '¡Cada intento te hace mejor!';
        roundActions.hidden = false;
    } catch (error) {
        countdown.hidden = true;
        roundStatus.textContent = 'Vamos a intentarlo de nuevo';
        showError(error.name === 'NotAllowedError'
            ? 'Necesitamos permiso para usar el micrófono. Actívalo e inténtalo otra vez.'
            : error.message || 'No se pudo grabar la voz. Inténtalo otra vez.');
        roundActions.hidden = false;
    }
}

async function chooseLevel(level) {
    selectedLevel = level;
    levelChip.textContent = `Nivel ${levelNames[level]}`;
    showView(roundView);
    roundStatus.textContent = 'Buscando una palabra...';
    countdown.hidden = true;
    try {
        const response = await fetch(`/api/word?level=${encodeURIComponent(level)}`);
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'No se pudo elegir una palabra.');
        selectedWord = data.word;
        roundWord.textContent = selectedWord;
        await playRound();
    } catch (error) {
        showError(error.message || 'No se pudo conectar con el juego.');
        roundActions.hidden = false;
    }
}

startButton.addEventListener('click', () => showView(levelsView));
document.querySelectorAll('[data-level]').forEach((button) => {
    button.addEventListener('click', () => chooseLevel(button.dataset.level));
});
document.querySelector('#change-level').addEventListener('click', () => showView(levelsView));
document.querySelector('#back-to-levels').addEventListener('click', () => showView(levelsView));
document.querySelector('#play-again').addEventListener('click', () => chooseLevel(selectedLevel));