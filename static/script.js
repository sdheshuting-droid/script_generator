/**
 * 短视频脚本生成器 - 前端交互脚本
 */

// 全局工具函数
const Utils = {
    // 显示 Toast 通知
    showToast(message, type = 'info') {
        const container = document.getElementById('toast-container') || this.createToastContainer();
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.textContent = message;
        container.appendChild(toast);
        
        requestAnimationFrame(() => {
            toast.classList.add('show');
        });
        
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    },
    
    createToastContainer() {
        const container = document.createElement('div');
        container.id = 'toast-container';
        container.className = 'toast-container';
        document.body.appendChild(container);
        return container;
    },
    
    // 复制文本到剪贴板
    async copyToClipboard(text) {
        try {
            await navigator.clipboard.writeText(text);
            this.showToast('已复制到剪贴板', 'success');
            return true;
        } catch (err) {
            // 降级处理
            const textarea = document.createElement('textarea');
            textarea.value = text;
            textarea.style.position = 'fixed';
            textarea.style.opacity = '0';
            document.body.appendChild(textarea);
            textarea.select();
            try {
                document.execCommand('copy');
                this.showToast('已复制到剪贴板', 'success');
                return true;
            } catch (e) {
                this.showToast('复制失败，请手动复制', 'error');
                return false;
            } finally {
                document.body.removeChild(textarea);
            }
        }
    },
    
    // 格式化时间
    formatTime(isoString) {
        if (!isoString) return '';
        const date = new Date(isoString);
        return date.toLocaleString('zh-CN', {
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit'
        });
    },
    
    // 防抖
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }
};

// 复制脚本功能
window.copyScript = function(btn) {
    const content = btn.closest('.result-card')?.querySelector('.script-content')?.textContent ||
                   btn.closest('.result-actions')?.nextElementSibling?.textContent;
    
    if (content) {
        Utils.copyToClipboard(content);
    } else {
        Utils.showToast('未找到脚本内容', 'error');
    }
};

// 删除历史记录
window.deleteHistory = async function(runId) {
    if (!confirm('确定要删除这条记录吗？此操作不可恢复。')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/history/${runId}`, {
            method: 'DELETE'
        });
        const data = await response.json();
        
        if (data.success) {
            const element = document.getElementById(`history-${runId}`);
            if (element) {
                element.style.opacity = '0';
                element.style.transform = 'translateX(100%)';
                setTimeout(() => element.remove(), 300);
            }
            Utils.showToast('删除成功', 'success');
        } else {
            Utils.showToast(data.error || '删除失败', 'error');
        }
    } catch (err) {
        Utils.showToast('删除失败: ' + err.message, 'error');
    }
};

// API 请求封装
const API = {
    async getProducts() {
        const response = await fetch('/api/products');
        return response.json();
    },
    
    async getProductDetail(productId) {
        const response = await fetch(`/api/products/${productId}`);
        return response.json();
    },
    
    async generateVersions(productId, originalScript) {
        const response = await fetch('/api/generate-versions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ product_id: productId, original_script: originalScript })
        });
        return response.json();
    },
    
    async generateScripts(productId, versions, activityKey, originalScript) {
        const response = await fetch('/api/generate-scripts', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                product_id: productId,
                versions: versions,
                activity_key: activityKey,
                original_script: originalScript
            })
        });
        return response.json();
    },
    
    async getTaskStatus(taskId) {
        const response = await fetch(`/api/task/${taskId}`);
        return response.json();
    },
    
    async getTaskResults(taskId) {
        const response = await fetch(`/api/task/${taskId}/results`);
        return response.json();
    },
    
    async getHistory() {
        const response = await fetch('/api/history');
        return response.json();
    }
};

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    console.log('短视频脚本生成器已加载');
});
