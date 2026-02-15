/**
 * Stock Report Application - Frontend JavaScript
 */

document.addEventListener('DOMContentLoaded', function() {
    // DOM Elements
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const uploadStatus = document.getElementById('uploadStatus');
    const uploadMessage = document.getElementById('uploadMessage');
    const dataSummary = document.getElementById('dataSummary');
    const calcOptions = document.getElementById('calcOptions');
    const calculateBtn = document.getElementById('calculateBtn');
    const results = document.getElementById('results');
    const showSampleBtn = document.getElementById('showSampleBtn');

    // Initialize event listeners
    initUploadHandlers();
    initCalculation();
    initSampleModal();

    /**
     * Initialize file upload handlers
     */
    function initUploadHandlers() {
        // Click to upload
        dropZone.addEventListener('click', () => fileInput.click());

        // File input change
        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                uploadFile(e.target.files[0]);
            }
        });

        // Drag and drop
        dropZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropZone.classList.add('dragover');
        });

        dropZone.addEventListener('dragleave', () => {
            dropZone.classList.remove('dragover');
        });

        dropZone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropZone.classList.remove('dragover');
            if (e.dataTransfer.files.length > 0) {
                uploadFile(e.dataTransfer.files[0]);
            }
        });
    }

    /**
     * Upload file to server
     */
    async function uploadFile(file) {
        // Validate file type
        if (!file.name.match(/\.(xlsx|xls)$/i)) {
            showUploadStatus('error', '请上传 Excel 文件 (.xlsx 或 .xls)');
            return;
        }

        showUploadStatus('info', '正在上传和解析文件...');

        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch('/api/upload', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();

            if (response.ok && result.success) {
                showUploadStatus('success', result.message);
                updateDataSummary(result.data);
                showCalculationOptions();
                // Reset previous results
                results.style.display = 'none';
            } else {
                showUploadStatus('error', result.detail || '上传失败');
            }
        } catch (error) {
            showUploadStatus('error', '网络错误: ' + error.message);
        }
    }

    /**
     * Show upload status message
     */
    function showUploadStatus(type, message) {
        uploadStatus.style.display = 'block';
        const alertClass = {
            'info': 'alert-info',
            'success': 'alert-success',
            'error': 'alert-danger'
        }[type] || 'alert-info';

        const icon = {
            'info': 'bi-info-circle',
            'success': 'bi-check-circle',
            'error': 'bi-exclamation-circle'
        }[type] || 'bi-info-circle';

        uploadStatus.querySelector('.alert').className = `alert ${alertClass} mb-0`;
        uploadMessage.innerHTML = `<i class="bi ${icon}"></i> ${message}`;
    }

    /**
     * Update data summary display
     */
    function updateDataSummary(data) {
        document.getElementById('statTransactions').textContent = data.transaction_count;
        document.getElementById('statStocks').textContent = data.stock_count;
        document.getElementById('statDateStart').textContent = data.date_range?.min || '-';
        document.getElementById('statDateEnd').textContent = data.date_range?.max || '-';

        // Set date inputs
        if (data.date_range) {
            document.getElementById('startDate').value = data.date_range.min;
            document.getElementById('endDate').value = data.date_range.max;
        }

        dataSummary.style.display = 'block';
    }

    /**
     * Show calculation options
     */
    function showCalculationOptions() {
        calcOptions.style.display = 'block';
    }

    /**
     * Initialize calculation handler
     */
    function initCalculation() {
        calculateBtn.addEventListener('click', async () => {
            const method = document.getElementById('calcMethod').value;
            const startDate = document.getElementById('startDate').value;
            const endDate = document.getElementById('endDate').value;

            calculateBtn.disabled = true;
            calculateBtn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> 计算中...';

            try {
                const response = await fetch('/api/calculate', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        method: method,
                        start_date: startDate || null,
                        end_date: endDate || null
                    })
                });

                const result = await response.json();

                if (response.ok && result.success) {
                    displayResults(result.data);
                } else {
                    alert('计算失败: ' + (result.detail || '未知错误'));
                }
            } catch (error) {
                alert('网络错误: ' + error.message);
            } finally {
                calculateBtn.disabled = false;
                calculateBtn.innerHTML = '<i class="bi bi-play-fill"></i> 计算收益';
            }
        });
    }

    /**
     * Display calculation results
     */
    function displayResults(data) {
        // Update method badge
        const methodText = data.method === 'fifo' ? 'FIFO 先进先出' : '加权平均成本';
        document.getElementById('resultMethod').textContent = methodText;

        // Update totals
        const totalProfit = document.getElementById('totalProfit');
        totalProfit.textContent = formatNumber(data.total_realized_profit);
        totalProfit.className = 'result-value ' +
            (data.total_realized_profit >= 0 ? 'profit-positive' : 'profit-negative');

        document.getElementById('totalFee').textContent = formatNumber(data.total_fee);
        document.getElementById('totalTxns').textContent = data.transaction_count;

        // Build stock table
        const tbody = document.getElementById('stockResults');
        tbody.innerHTML = '';

        data.stocks.forEach(stock => {
            const profitClass = stock.realized_profit >= 0 ? 'profit-positive' : 'profit-negative';
            const row = `
                <tr>
                    <td><strong>${escapeHtml(stock.symbol)}</strong></td>
                    <td>${escapeHtml(stock.name)}</td>
                    <td>${stock.total_buy_quantity}</td>
                    <td>${stock.total_sell_quantity}</td>
                    <td>${formatNumber(stock.total_buy_amount)}</td>
                    <td>${formatNumber(stock.total_sell_amount)}</td>
                    <td>${formatNumber(stock.total_fee)}</td>
                    <td class="${profitClass}">${formatNumber(stock.realized_profit)}</td>
                    <td>${stock.remaining_quantity}</td>
                </tr>
            `;
            tbody.innerHTML += row;
        });

        // Show results section
        results.style.display = 'block';
        results.scrollIntoView({ behavior: 'smooth' });
    }

    /**
     * Initialize sample data modal
     */
    function initSampleModal() {
        showSampleBtn.addEventListener('click', async () => {
            try {
                const response = await fetch('/api/sample');
                const result = await response.json();

                if (result.success) {
                    // Populate column info
                    const columnInfo = document.getElementById('columnInfo');
                    columnInfo.innerHTML = '';
                    result.columns.forEach(col => {
                        const required = col.required ?
                            '<span class="badge bg-danger">必需</span>' :
                            '<span class="badge bg-secondary">可选</span>';
                        columnInfo.innerHTML += `
                            <tr>
                                <td>${col.name}</td>
                                <td><code>${col.english}</code></td>
                                <td>${col.type}</td>
                                <td>${required}</td>
                            </tr>
                        `;
                    });

                    // Populate sample data
                    document.getElementById('sampleData').textContent =
                        JSON.stringify(result.sample_data, null, 2);

                    // Show modal
                    const modal = new bootstrap.Modal(document.getElementById('sampleModal'));
                    modal.show();
                }
            } catch (error) {
                alert('加载示例数据失败: ' + error.message);
            }
        });
    }

    /**
     * Format number with comma separators
     */
    function formatNumber(num) {
        return new Intl.NumberFormat('zh-CN', {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        }).format(num);
    }

    /**
     * Escape HTML to prevent XSS
     */
    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
});
