// 摄像头功能诊断脚本

console.log('=== 摄像头功能诊断开始 ===');

// 1. 检查浏览器支持
console.log('1. 检查浏览器支持...');
if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
    console.log('✓ 浏览器支持getUserMedia');
} else {
    console.error('✗ 浏览器不支持getUserMedia');
}

// 2. 检查DOM元素
console.log('2. 检查DOM元素...');
const elements = {
    startCameraBtn: document.getElementById('startCameraBtn'),
    stopCameraBtn: document.getElementById('stopCameraBtn'),
    captureFrameBtn: document.getElementById('captureFrameBtn'),
    cameraVideo: document.getElementById('cameraVideo'),
    cameraCanvas: document.getElementById('cameraCanvas'),
    cameraStatus: document.getElementById('cameraStatus'),
    captureInterval: document.getElementById('captureInterval'),
    enableNotifications: document.getElementById('enableNotifications')
};

for (const [name, element] of Object.entries(elements)) {
    if (element) {
        console.log(`✓ ${name}: 找到`);
    } else {
        console.error(`✗ ${name}: 未找到`);
    }
}

// 3. 检查摄像头权限
console.log('3. 检查摄像头权限...');
navigator.mediaDevices.getUserMedia({ video: true })
    .then(stream => {
        console.log('✓ 摄像头权限已授予');
        stream.getTracks().forEach(track => track.stop());
    })
    .catch(error => {
        console.error('✗ 摄像头权限被拒绝:', error);
    });

// 4. 测试API连接
console.log('4. 测试API连接...');
fetch('/api/camera/status')
    .then(response => response.json())
    .then(data => {
        console.log('✓ API连接成功:', data);
    })
    .catch(error => {
        console.error('✗ API连接失败:', error);
    });

console.log('=== 诊断完成 ===');
