document.addEventListener('DOMContentLoaded', function() {
    initTabs();
    initImageAnalysis();
    initVideoAnalysis();
    initCameraMonitoring();
    initTimeline();
    initHistory();
});

function initTabs() {
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');
    
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabId = btn.dataset.tab;
            
            tabBtns.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));
            
            btn.classList.add('active');
            document.getElementById(tabId + '-tab').classList.add('active');
        });
    });
}

function initImageAnalysis() {
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');
    const preview = document.getElementById('preview');
    const previewImage = document.getElementById('previewImage');
    const analyzeBtn = document.getElementById('analyzeBtn');
    const loading = document.getElementById('loading');
    const result = document.getElementById('result');
    
    uploadArea.addEventListener('click', () => fileInput.click());
    
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleImageFile(files[0]);
        }
    });
    
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleImageFile(e.target.files[0]);
        }
    });
    
    function handleImageFile(file) {
        if (!file.type.startsWith('image/')) {
            alert('请上传图片文件！');
            return;
        }
        
        const reader = new FileReader();
        reader.onload = (e) => {
            previewImage.src = e.target.result;
            preview.style.display = 'block';
            result.style.display = 'none';
        };
        reader.readAsDataURL(file);
        
        analyzeBtn.onclick = () => analyzeImage(file);
    }
    
    async function analyzeImage(file) {
        const formData = new FormData();
        formData.append('image', file);
        
        analyzeBtn.disabled = true;
        loading.style.display = 'block';
        result.style.display = 'none';
        
        try {
            const response = await fetch('/analyze', {
                method: 'POST',
                body: formData
            });
            
            const data = await response.json();
            
            if (data.success) {
                displayResult(data.data);
            } else {
                alert('分析失败：' + data.error);
            }
        } catch (error) {
            alert('分析失败：' + error.message);
        } finally {
            analyzeBtn.disabled = false;
            loading.style.display = 'none';
        }
    }
    
    function displayResult(data) {
        document.getElementById('expression').textContent = data.expression;
        document.getElementById('emotionIntensity').textContent = data.emotion_intensity + '/10';
        document.getElementById('eyeState').textContent = data.eye_state;
        document.getElementById('mouthState').textContent = data.mouth_state;
        document.getElementById('overallState').textContent = data.overall_state;
        document.getElementById('confidence').textContent = (data.confidence * 100).toFixed(2) + '%';
        
        const suggestionsList = document.getElementById('suggestions');
        suggestionsList.innerHTML = '';
        data.suggestions.forEach(suggestion => {
            const li = document.createElement('li');
            li.textContent = suggestion;
            suggestionsList.appendChild(li);
        });
        
        result.style.display = 'block';
    }
}

function initVideoAnalysis() {
    const videoUploadArea = document.getElementById('videoUploadArea');
    const videoInput = document.getElementById('videoInput');
    const videoPreview = document.getElementById('videoPreview');
    const previewVideo = document.getElementById('previewVideo');
    const analyzeVideoBtn = document.getElementById('analyzeVideoBtn');
    const videoLoading = document.getElementById('videoLoading');
    const videoResult = document.getElementById('videoResult');
    
    videoUploadArea.addEventListener('click', () => videoInput.click());
    
    videoUploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        videoUploadArea.classList.add('dragover');
    });
    
    videoUploadArea.addEventListener('dragleave', () => {
        videoUploadArea.classList.remove('dragover');
    });
    
    videoUploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        videoUploadArea.classList.remove('dragover');
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleVideoFile(files[0]);
        }
    });
    
    videoInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleVideoFile(e.target.files[0]);
        }
    });
    
    function handleVideoFile(file) {
        if (!file.type.startsWith('video/')) {
            alert('请上传视频文件！');
            return;
        }
        
        const url = URL.createObjectURL(file);
        previewVideo.src = url;
        videoPreview.style.display = 'block';
        videoResult.style.display = 'none';
        
        analyzeVideoBtn.onclick = () => analyzeVideo(file);
    }
    
    async function analyzeVideo(file) {
        const formData = new FormData();
        formData.append('video', file);
        
        analyzeVideoBtn.disabled = true;
        videoLoading.style.display = 'block';
        videoResult.style.display = 'none';
        
        try {
            console.log('开始上传视频，文件大小:', (file.size / 1024 / 1024).toFixed(2), 'MB');
            
            const response = await fetch('/api/video/analyze', {
                method: 'POST',
                body: formData
            });
            
            console.log('响应状态:', response.status, response.statusText);
            
            // 检查响应状态
            if (response.status === 413) {
                const errorData = await response.json();
                alert('文件太大：' + errorData.error);
                return;
            }
            
            if (!response.ok) {
                const errorText = await response.text();
                console.error('服务器错误:', errorText);
                alert('服务器错误：' + response.status + ' ' + response.statusText);
                return;
            }
            
            const responseText = await response.text();
            console.log('响应内容:', responseText.substring(0, 500));
            
            let data;
            try {
                data = JSON.parse(responseText);
            } catch (parseError) {
                console.error('JSON解析错误:', parseError);
                alert('服务器返回了无效数据');
                return;
            }
            
            if (data.success) {
                displayVideoResults(data.results);
            } else {
                alert('分析失败：' + data.error);
            }
        } catch (error) {
            console.error('上传错误:', error);
            alert('分析失败：' + error.message);
        } finally {
            analyzeVideoBtn.disabled = false;
            videoLoading.style.display = 'none';
        }
    }
    
    function displayVideoResults(results) {
        const resultsList = document.getElementById('videoResultsList');
        resultsList.innerHTML = '';
        
        results.forEach((result, index) => {
            const div = document.createElement('div');
            div.className = 'video-result-item';
            div.innerHTML = `
                <h4>帧 ${index + 1}</h4>
                <p>表情：${result.data.expression}</p>
                <p>情绪强度：${result.data.emotion_intensity}/10</p>
                <p>整体状态：${result.data.overall_state}</p>
                ${result.is_negative ? '<p class="negative-emotion">⚠️ 检测到负面情绪</p>' : ''}
            `;
            resultsList.appendChild(div);
        });
        
        videoResult.style.display = 'block';
    }
}

function initCameraMonitoring() {
    const startCameraBtn = document.getElementById('startCameraBtn');
    const stopCameraBtn = document.getElementById('stopCameraBtn');
    const captureFrameBtn = document.getElementById('captureFrameBtn');
    const cameraVideo = document.getElementById('cameraVideo');
    const cameraCanvas = document.getElementById('cameraCanvas');
    const cameraStatus = document.getElementById('cameraStatus');
    const captureInterval = document.getElementById('captureInterval');
    const enableNotifications = document.getElementById('enableNotifications');
    
    let stream = null;
    let monitoringInterval = null;
    
    startCameraBtn.addEventListener('click', startCamera);
    stopCameraBtn.addEventListener('click', stopCamera);
    captureFrameBtn.addEventListener('click', captureFrame);
    
    async function startCamera() {
        console.log('开始启动摄像头...');
        try {
            // 先尝试停止任何现有的监控
            console.log('先停止任何现有的监控...');
            try {
                await fetch('/api/camera/stop', { method: 'POST' });
            } catch (e) {
                console.log('停止监控请求失败（可能监控未运行）:', e);
            }
            
            stream = await navigator.mediaDevices.getUserMedia({ video: true });
            console.log('摄像头访问成功');
            cameraVideo.srcObject = stream;
            
            const interval = parseInt(captureInterval.value) * 1000;
            const notificationsEnabled = enableNotifications.checked;
            console.log('捕获间隔:', interval, '毫秒');
            
            const response = await fetch('/api/camera/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ interval: interval / 1000 })
            });
            
            // 检查响应内容类型
            const contentType = response.headers.get('content-type');
            console.log('响应内容类型:', contentType);
            
            let data;
            const responseText = await response.text();
            console.log('原始响应:', responseText.substring(0, 200));
            
            try {
                data = JSON.parse(responseText);
            } catch (parseError) {
                console.error('JSON解析错误:', parseError);
                cameraStatus.innerHTML = '<p>摄像头状态：服务器错误 - 请检查控制台</p>';
                alert('服务器返回了无效数据，请检查网络连接和服务器状态');
                stopCamera();
                return;
            }
            
            console.log('服务器响应:', data);
            
            if (data.success) {
                cameraStatus.innerHTML = '<p>摄像头状态：监测中</p>';
                
                monitoringInterval = setInterval(captureFrame, interval);
                console.log('定时器已启动，间隔:', interval, '毫秒');
            } else {
                console.error('启动失败：', data.error);
                cameraStatus.innerHTML = '<p>摄像头状态：启动失败 - ' + (data.error || '未知错误') + '</p>';
                alert('启动失败：' + (data.error || '未知错误'));
                stopCamera();
            }
        } catch (error) {
            console.error('摄像头启动错误:', error);
            cameraStatus.innerHTML = '<p>摄像头状态：错误 - ' + error.message + '</p>';
            alert('无法访问摄像头：' + error.message);
        }
    }
    
    function stopCamera() {
        if (stream) {
            stream.getTracks().forEach(track => track.stop());
            stream = null;
        }
        
        if (monitoringInterval) {
            clearInterval(monitoringInterval);
            monitoringInterval = null;
        }
        
        fetch('/api/camera/stop', { method: 'POST' });
        cameraStatus.innerHTML = '<p>摄像头状态：已停止</p>';
    }
    
    async function captureFrame() {
        console.log('开始捕获帧...');
        if (!stream) {
            console.log('摄像头流不可用');
            return;
        }
        
        const canvas = cameraCanvas;
        const context = canvas.getContext('2d');
        canvas.width = cameraVideo.videoWidth;
        canvas.height = cameraVideo.videoHeight;
        console.log('画布尺寸:', canvas.width, 'x', canvas.height);
        context.drawImage(cameraVideo, 0, 0);
        
        canvas.toBlob(async (blob) => {
            console.log('Blob创建成功，大小:', blob.size);
            const reader = new FileReader();
            reader.onloadend = async () => {
                const base64 = reader.result.split(',')[1];
                console.log('Base64数据长度:', base64.length);
                
                const response = await fetch('/api/camera/analyze', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ image: base64, mime_type: 'image/jpeg' })
                });
                
                const data = await response.json();
                console.log('分析结果:', data);
                
                if (data.success && data.is_negative) {
                    cameraStatus.innerHTML = `<p>摄像头状态：监测中 - ⚠️ 检测到负面情绪：${data.data.expression}</p>`;
                }
            };
            reader.readAsDataURL(blob);
        }, 'image/jpeg');
    }
}

function initTimeline() {
    const refreshTimelineBtn = document.getElementById('refreshTimelineBtn');
    const timelineHours = document.getElementById('timelineHours');
    const timelineActions = document.getElementById('timelineActions');
    const selectAllCheckbox = document.getElementById('selectAllTimelineCheckbox');
    const exportTimelineBtn = document.getElementById('exportTimelineBtn');
    const deleteTimelineBtn = document.getElementById('deleteTimelineBtn');
    const selectedCount = document.getElementById('timelineSelectedCount');
    
    let currentRecords = [];
    let selectedIds = new Set();
    
    refreshTimelineBtn.addEventListener('click', loadTimeline);
    timelineHours.addEventListener('change', loadTimeline);
    
    // 全选/取消全选
    selectAllCheckbox.addEventListener('change', (e) => {
        if (e.target.checked) {
            currentRecords.forEach(record => selectedIds.add(record.id));
        } else {
            selectedIds.clear();
        }
        updateSelectionUI();
    });
    
    // 导出选中
    exportTimelineBtn.addEventListener('click', exportSelectedRecords);
    
    // 删除选中
    deleteTimelineBtn.addEventListener('click', deleteSelectedRecords);
    
    loadTimeline();
    
    async function loadTimeline() {
        const hours = parseInt(timelineHours.value);
        
        try {
            const [summaryResponse, trendsResponse, recordsResponse] = await Promise.all([
                fetch(`/api/timeline/summary?hours=${hours}`),
                fetch(`/api/timeline/trends?hours=${hours}`),
                fetch(`/api/timeline?hours=${hours}`)
            ]);
            
            const summary = await summaryResponse.json();
            const trends = await trendsResponse.json();
            const records = await recordsResponse.json();
            
            currentRecords = records.records || [];
            selectedIds.clear();
            selectAllCheckbox.checked = false;
            
            displayTimelineSummary(summary);
            displayTimelineTrends(trends.trends);
            displayTimelineRecords(currentRecords);
            updateSelectionUI();
        } catch (error) {
            console.error('加载时间线失败：', error);
        }
    }
    
    function displayTimelineSummary(summary) {
        const content = document.getElementById('summaryContent');
        content.innerHTML = `
            <p>总记录数：${summary.total_records}</p>
            <p>负面情绪：${summary.negative_count}</p>
            <p>正面情绪：${summary.positive_count}</p>
            <p>中性情绪：${summary.neutral_count}</p>
            <p>平均情绪强度：${summary.average_intensity.toFixed(2)}</p>
        `;
    }
    
    function displayTimelineTrends(trends) {
        const content = document.getElementById('trendsContent');
        if (trends.length === 0) {
            content.innerHTML = '<p>暂无趋势数据</p>';
            return;
        }
        
        content.innerHTML = trends.map(trend => `
            <div class="trend-item">
                <p>时间：${trend.hour}</p>
                <p>检测次数：${trend.count}</p>
                <p>平均强度：${trend.average_intensity.toFixed(2)}</p>
            </div>
        `).join('');
    }
    
    function displayTimelineRecords(records) {
        const list = document.getElementById('timelineRecordsList');
        if (records.length === 0) {
            list.innerHTML = '<p>暂无记录</p>';
            timelineActions.style.display = 'none';
            return;
        }
        
        timelineActions.style.display = 'flex';
        
        list.innerHTML = records.map(record => `
            <div class="timeline-record-item" data-id="${record.id}">
                <label class="record-checkbox-label">
                    <input type="checkbox" class="record-checkbox" data-id="${record.id}" 
                           ${selectedIds.has(record.id) ? 'checked' : ''}>
                </label>
                <div class="record-content">
                    <p>时间：${new Date(record.created_at).toLocaleString()}</p>
                    <p>表情：${record.expression}</p>
                    <p>情绪强度：${record.emotion_intensity}/10</p>
                    <p>整体状态：${record.overall_state}</p>
                </div>
            </div>
        `).join('');
        
        // 绑定复选框事件
        list.querySelectorAll('.record-checkbox').forEach(checkbox => {
            checkbox.addEventListener('change', (e) => {
                const id = parseInt(e.target.dataset.id);
                if (e.target.checked) {
                    selectedIds.add(id);
                } else {
                    selectedIds.delete(id);
                }
                updateSelectionUI();
            });
        });
    }
    
    function updateSelectionUI() {
        selectedCount.textContent = `已选择 ${selectedIds.size} 条`;
        
        // 更新全选框状态
        if (currentRecords.length > 0 && selectedIds.size === currentRecords.length) {
            selectAllCheckbox.checked = true;
            selectAllCheckbox.indeterminate = false;
        } else if (selectedIds.size > 0) {
            selectAllCheckbox.checked = false;
            selectAllCheckbox.indeterminate = true;
        } else {
            selectAllCheckbox.checked = false;
            selectAllCheckbox.indeterminate = false;
        }
        
        // 更新记录复选框状态
        document.querySelectorAll('.record-checkbox').forEach(checkbox => {
            const id = parseInt(checkbox.dataset.id);
            checkbox.checked = selectedIds.has(id);
        });
    }
    
    async function exportSelectedRecords() {
        if (selectedIds.size === 0) {
            alert('请先选择要导出的记录');
            return;
        }
        
        const format = confirm('导出为CSV格式？\n点击"确定"导出CSV，点击"取消"导出JSON') ? 'csv' : 'json';
        
        try {
            const response = await fetch('/api/timeline/export', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    ids: Array.from(selectedIds),
                    format: format
                })
            });
            
            if (!response.ok) {
                throw new Error('导出失败');
            }
            
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `timeline_export_${new Date().toISOString().slice(0,10)}.${format}`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            
            alert(`成功导出 ${selectedIds.size} 条记录`);
        } catch (error) {
            console.error('导出失败：', error);
            alert('导出失败：' + error.message);
        }
    }
    
    async function deleteSelectedRecords() {
        if (selectedIds.size === 0) {
            alert('请先选择要删除的记录');
            return;
        }
        
        if (!confirm(`确定要删除选中的 ${selectedIds.size} 条记录吗？\n此操作不可恢复！`)) {
            return;
        }
        
        try {
            const response = await fetch('/api/timeline/delete', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    ids: Array.from(selectedIds)
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                alert(`成功删除 ${data.deleted_count} 条记录`);
                selectedIds.clear();
                loadTimeline();
            } else {
                alert('删除失败：' + (data.error || '未知错误'));
            }
        } catch (error) {
            console.error('删除失败：', error);
            alert('删除失败：' + error.message);
        }
    }
}

function initHistory() {
    const refreshHistoryBtn = document.getElementById('refreshHistoryBtn');
    const historyType = document.getElementById('historyType');
    const historyLimit = document.getElementById('historyLimit');
    const historyActions = document.getElementById('historyActions');
    const selectAllCheckbox = document.getElementById('selectAllCheckbox');
    const exportHistoryBtn = document.getElementById('exportHistoryBtn');
    const deleteHistoryBtn = document.getElementById('deleteHistoryBtn');
    const selectedCount = document.getElementById('selectedCount');
    
    let currentRecords = [];
    let selectedIds = new Set();
    
    refreshHistoryBtn.addEventListener('click', loadHistory);
    historyType.addEventListener('change', loadHistory);
    historyLimit.addEventListener('change', loadHistory);
    
    // 全选/取消全选
    selectAllCheckbox.addEventListener('change', (e) => {
        if (e.target.checked) {
            currentRecords.forEach(record => selectedIds.add(record.id));
        } else {
            selectedIds.clear();
        }
        updateSelectionUI();
    });
    
    // 导出选中记录
    exportHistoryBtn.addEventListener('click', exportSelectedRecords);
    
    // 删除选中记录
    deleteHistoryBtn.addEventListener('click', deleteSelectedRecords);
    
    loadHistory();
    
    async function loadHistory() {
        const type = historyType.value;
        const limit = parseInt(historyLimit.value);
        
        console.log('加载历史记录，类型:', type, '限制:', limit);
        
        try {
            const [summaryResponse, recordsResponse] = await Promise.all([
                fetch(`/api/history/summary?type=${type}`),
                fetch(`/api/history?type=${type}&limit=${limit}`)
            ]);
            
            const summary = await summaryResponse.json();
            const recordsData = await recordsResponse.json();
            
            console.log('历史记录统计:', summary);
            console.log('历史记录数据:', recordsData);
            
            currentRecords = recordsData.records || [];
            selectedIds.clear(); // 清空选择
            selectAllCheckbox.checked = false;
            
            displayHistorySummary(summary);
            displayHistoryRecords(currentRecords);
            updateSelectionUI();
        } catch (error) {
            console.error('加载历史记录失败：', error);
        }
    }
    
    function displayHistorySummary(summary) {
        const content = document.getElementById('historySummaryContent');
        content.innerHTML = `
            <p>总记录数：${summary.total_records || 0}</p>
            <p>负面情绪：${summary.negative_count || 0}</p>
            <p>正面情绪：${summary.positive_count || 0}</p>
            <p>时间范围：${summary.time_range || '无'}</p>
        `;
    }
    
    function displayHistoryRecords(records) {
        const list = document.getElementById('historyRecordsList');
        if (records.length === 0) {
            list.innerHTML = '<p>暂无记录</p>';
            historyActions.style.display = 'none';
            return;
        }
        
        historyActions.style.display = 'flex';
        
        list.innerHTML = records.map(record => `
            <div class="history-record-item" data-id="${record.id}">
                <label class="record-checkbox-label">
                    <input type="checkbox" class="record-checkbox" data-id="${record.id}" 
                        ${selectedIds.has(record.id) ? 'checked' : ''}>
                </label>
                <div class="record-content">
                    <p>时间：${new Date(record.created_at).toLocaleString()}</p>
                    <p>类型：${record.detection_type}</p>
                    ${record.analysis_result ? `
                        <p>表情：${record.analysis_result.expression}</p>
                        <p>整体状态：${record.analysis_result.overall_state}</p>
                        ${record.is_negative_emotion ? '<p class="negative-emotion">⚠️ 负面情绪</p>' : ''}
                    ` : ''}
                </div>
            </div>
        `).join('');
        
        // 添加复选框事件监听
        list.querySelectorAll('.record-checkbox').forEach(checkbox => {
            checkbox.addEventListener('change', (e) => {
                const id = parseInt(e.target.dataset.id);
                if (e.target.checked) {
                    selectedIds.add(id);
                } else {
                    selectedIds.delete(id);
                }
                updateSelectionUI();
            });
        });
    }
    
    function updateSelectionUI() {
        selectedCount.textContent = `已选择 ${selectedIds.size} 条`;
        
        // 更新全选复选框状态
        if (currentRecords.length > 0) {
            selectAllCheckbox.checked = selectedIds.size === currentRecords.length;
        }
        
        // 更新按钮状态
        const hasSelection = selectedIds.size > 0;
        exportHistoryBtn.disabled = !hasSelection;
        deleteHistoryBtn.disabled = !hasSelection;
        
        // 更新列表中复选框状态
        document.querySelectorAll('.record-checkbox').forEach(checkbox => {
            const id = parseInt(checkbox.dataset.id);
            checkbox.checked = selectedIds.has(id);
        });
    }
    
    async function exportSelectedRecords() {
        if (selectedIds.size === 0) {
            alert('请先选择要导出的记录');
            return;
        }
        
        const format = confirm('导出为CSV格式？\n点击"确定"导出CSV，点击"取消"导出JSON') ? 'csv' : 'json';
        
        try {
            const response = await fetch('/api/history/export', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    ids: Array.from(selectedIds),
                    format: format
                })
            });
            
            if (!response.ok) {
                throw new Error('导出失败');
            }
            
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `history_export_${new Date().toISOString().slice(0, 10)}.${format}`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
            
            alert(`成功导出 ${selectedIds.size} 条记录`);
        } catch (error) {
            console.error('导出失败：', error);
            alert('导出失败：' + error.message);
        }
    }
    
    async function deleteSelectedRecords() {
        if (selectedIds.size === 0) {
            alert('请先选择要删除的记录');
            return;
        }
        
        if (!confirm(`确定要删除选中的 ${selectedIds.size} 条记录吗？\n此操作不可恢复！`)) {
            return;
        }
        
        try {
            const response = await fetch('/api/history/delete', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    ids: Array.from(selectedIds)
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                alert(`成功删除 ${data.deleted_count} 条记录`);
                selectedIds.clear();
                loadHistory(); // 刷新列表
            } else {
                alert('删除失败：' + data.error);
            }
        } catch (error) {
            console.error('删除失败：', error);
            alert('删除失败：' + error.message);
        }
    }
}
