class TerrifiXWeb {
    constructor() {
        this.audioContext = null;
        this.source = null;
        this.processor = null;
        this.isRecording = false;
        
        this.startBtn = document.getElementById("startBtn");
        this.stopBtn = document.getElementById("stopBtn");
        this.statusEl = document.getElementById("status");
        this.intensityEl = document.getElementById("intensityVal");
        this.textEl = document.getElementById("recognizedText");
        this.alertsEl = document.getElementById("alertsList");
        this.debugEl = document.getElementById("debugInfo");
        
        this.bindEvents();
    }
    
    bindEvents() {
        this.startBtn.onclick = () => this.startRecording();
        this.stopBtn.onclick = () => this.stopRecording();
    }
    
    async startRecording() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ 
                audio: {
                    sampleRate: 16000,
                    channelCount: 1,
                    echoCancellation: true,
                    noiseSuppression: true
                }
            });
            
            // Create Web Audio API pipeline
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)({ 
                sampleRate: 16000 
            });
            
            this.source = this.audioContext.createMediaStreamSource(stream);
            this.processor = this.audioContext.createScriptProcessor(4096, 1, 1);
            
            this.processor.onaudioprocess = (event) => {
                const inputData = event.inputBuffer.getChannelData(0);
                // Convert Float32 [-1,1] → Int16 PCM
                const pcmData = new Int16Array(inputData.length);
                for (let i = 0; i < inputData.length; i++) {
                    pcmData[i] = Math.max(-32768, Math.min(32767, inputData[i] * 32768));
                }
                this.sendAudioChunk(pcmData.buffer);
            };
            
            this.source.connect(this.processor);
            this.processor.connect(this.audioContext.destination);
            
            this.isRecording = true;
            this.updateUI(true);
            this.updateStatus('🎤 Listening... (Raw PCM 16kHz)', 'listening');
            
        } catch (err) {
            console.error('Audio setup error:', err);
            this.updateStatus('❌ Audio setup failed', 'error');
        }
    }
    
    stopRecording() {
        if (this.processor) {
            this.processor.disconnect();
        }
        if (this.source) {
            this.source.disconnect();
        }
        if (this.audioContext) {
            this.audioContext.close();
        }
        this.isRecording = false;
        this.updateUI(false);
        this.updateStatus('⏹️ Stopped', 'idle');
    }
    
    async sendAudioChunk(pcmBuffer) {
        try {
            // Send raw Int16 PCM bytes
            const response = await fetch('/api/process-audio', {
                method: 'POST',
                headers: { 'Content-Type': 'application/octet-stream' },
                body: pcmBuffer
            });
            
            const data = await response.json();
            this.updateDisplay(data);
            
        } catch (err) {
            console.error('Send error:', err);
        }
    }
    
    updateDisplay(data) {
        this.intensityEl.textContent = `${data.intensity_db} dB`;
        if (data.loud) this.intensityEl.style.color = 'orange';
        
        if (data.text) {
            this.textEl.textContent = data.text;
        }
        
        if (data.alert_reasons?.length > 0) {
            data.alert_reasons.forEach(reason => {
                const li = document.createElement('li');
                li.className = 'alert-item';
                li.textContent = `🚨 ${reason}`;
                this.alertsEl.appendChild(li);
            });
            this.alertsEl.scrollTop = this.alertsEl.scrollHeight;
        }
        
        this.updateDebug(data);
    }
    
    updateUI(recording) {
        this.startBtn.disabled = recording;
        this.stopBtn.disabled = !recording;
    }
    
    updateStatus(message, type) {
        this.statusEl.textContent = message;
        this.statusEl.className = `status ${type}`;
    }
    
    updateDebug(data) {
        this.debugEl.textContent = JSON.stringify(data, null, 2);
    }
}

new TerrifiXWeb();
