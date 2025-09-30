// Глобальные переменные
let productionData = [
    {"Nr": 1, "Sekcja": "Główna", "Mokre_netto": 3210, "Suche_netto": 2950, "Kolor": "Biały", "Pojemnik": "Boks"},
    {"Nr": 2, "Sekcja": "Główna", "Mokre_netto": 3240, "Suche_netto": 2970, "Kolor": "Biały", "Pojemnik": "Boks"},
    {"Nr": 3, "Sekcja": "Główna", "Mokre_netto": 3270, "Suche_netto": 2925, "Kolor": "Biały", "Pojemnik": "Boks"},
    {"Nr": 4, "Sekcja": "Główna", "Mokre_netto": 2830, "Suche_netto": 2580, "Kolor": "Biały", "Pojemnik": "MW4"},
    {"Nr": 5, "Sekcja": "Główna", "Mokre_netto": 2820, "Suche_netto": 2510, "Kolor": "Biały", "Pojemnik": "MW4"},
    {"Nr": 1, "Sekcja": "Boczna", "Mokre_netto": 2290, "Suche_netto": 2100, "Kolor": "", "Pojemnik": "MW1"},
    {"Nr": 2, "Sekcja": "Boczna", "Mokre_netto": 0, "Suche_netto": 2100, "Kolor": "", "Pojemnik": "MW1"},
    {"Nr": 3, "Sekcja": "Boczna", "Mokre_netto": 2440, "Suche_netto": 2110, "Kolor": "", "Pojemnik": ""},
    {"Nr": 4, "Sekcja": "Boczna", "Mokre_netto": 2530, "Suche_netto": 2245, "Kolor": "", "Pojemnik": ""},
    {"Nr": 5, "Sekcja": "Boczna", "Mokre_netto": 2570, "Suche_netto": 2365, "Kolor": "Brązowe", "Pojemnik": "WW1"},
    {"Nr": 6, "Sekcja": "Boczna", "Mokre_netto": 2610, "Suche_netto": 2405, "Kolor": "Brązowe", "Pojemnik": "WW1"},
    {"Nr": 7, "Sekcja": "Boczna", "Mokre_netto": 2555, "Suche_netto": 2340, "Kolor": "Brązowe", "Pojemnik": "WW1"},
    {"Nr": 8, "Sekcja": "Boczna", "Mokre_netto": 2550, "Suche_netto": 0, "Kolor": "Biały", "Pojemnik": "Susz"}
];

let filteredData = [...productionData];
let sortColumn = null;
let sortDirection = 'asc';
let currentEditingCell = null;
let editingRecordId = null;
let tasks = [];
let changeHistory = [];
let charts = {};

async function bootFromConfig(){
    try{
      const cfg = await fetch('app_config.json').then(r=>r.json());
      if (cfg?.title) document.title = cfg.title;
      if (cfg?.data_source){
        const raw = await fetch(cfg.data_source).then(r=>r.text());
        productionData = parseCsvToRecords(raw);
      }
    }catch(e){ /* тихо падаем на демо-данных */ }
  }
  
  function parseCsvToRecords(text){
    // поддержка CRLF, ; и ,; устойчивость к кавычкам
    const lines = text.replace(/\r/g,'').split('\n').filter(Boolean);
    if (lines.length < 2) return [];
    let heads = lines[0].split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)|;(?=(?:[^"]*"[^"]*")*[^"]*$)/).map(h=>h.replace(/(^"|"$)/g,'').trim());
    const want = ['Nr','Sekcja','Mokre_netto','Suche_netto','Kolor','Pojemnik'];
    // маппинг по ключам, если порядок иной
    const idx = want.map(k=>heads.indexOf(k));
    return lines.slice(1).map(row=>{
      const parts = row.split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)|;(?=(?:[^"]*"[^"]*")*[^"]*$)/).map(v=>v.replace(/(^"|"$)/g,'').trim());
      const obj = {};
      want.forEach((k,i)=>{
        const val = idx[i] >= 0 ? parts[idx[i]] ?? '' : '';
        obj[k] = ['Nr','Mokre_netto','Suche_netto'].includes(k) ? (parseFloat(val.replace(',', '.'))||0) : val;
      });
      return obj;
    }).filter(o => Object.keys(o).length);
  }

// Инициализация приложения
document.addEventListener('DOMContentLoaded', async function() {
    await bootFromConfig();
    initializeApp();
  });

function initializeApp() {
    setupNavigation();
    setupFilters();
    setupTable();
    setupModals();
    setupTasks();
    setupExport();
    loadData();
    updateAnalytics();
    updateTaskStats();
    addToHistory('Приложение запущено', 'system');
}

// Навигация между разделами
function setupNavigation() {
    const menuItems = document.querySelectorAll('.menu-item');
    const sections = document.querySelectorAll('.content-section');

    menuItems.forEach(item => {
        item.addEventListener('click', function(e) {
            e.preventDefault();
            const targetSection = this.dataset.section;

            // Обновляем активные элементы меню
            menuItems.forEach(mi => mi.classList.remove('active'));
            this.classList.add('active');

            // Показываем нужную секцию
            sections.forEach(section => section.classList.remove('active'));
            document.getElementById(targetSection).classList.add('active');

            // Обновляем диаграммы при переходе в аналитику
            if (targetSection === 'analytics') {
                setTimeout(updateCharts, 100);
            }
        });
    });
}

// Настройка фильтров
function setupFilters() {
    const searchInput = document.getElementById('searchInput');
    const sectionFilter = document.getElementById('sectionFilter');
    const colorFilter = document.getElementById('colorFilter');
    const containerFilter = document.getElementById('containerFilter');
    const clearFiltersBtn = document.getElementById('clearFiltersBtn');

    // Заполняем опции фильтров
    populateFilterOptions();

    // Обработчики событий для фильтров
    searchInput.addEventListener('input', applyFilters);
    sectionFilter.addEventListener('change', applyFilters);
    colorFilter.addEventListener('change', applyFilters);
    containerFilter.addEventListener('change', applyFilters);

    clearFiltersBtn.addEventListener('click', function() {
        searchInput.value = '';
        sectionFilter.value = '';
        colorFilter.value = '';
        containerFilter.value = '';
        applyFilters();
    });
}

function populateFilterOptions() {
    const sections = [...new Set(productionData.map(item => item.Sekcja))];
    const colors = [...new Set(productionData.map(item => item.Kolor).filter(color => color))];
    const containers = [...new Set(productionData.map(item => item.Pojemnik).filter(container => container))];

    populateSelect('sectionFilter', sections);
    populateSelect('colorFilter', colors);
    populateSelect('containerFilter', containers);
}

function populateSelect(selectId, options) {
    const select = document.getElementById(selectId);
    const currentValue = select.value;
    
    // Очищаем опции кроме первой
    while (select.children.length > 1) {
        select.removeChild(select.lastChild);
    }

    options.forEach(option => {
        const optionElement = document.createElement('option');
        optionElement.value = option;
        optionElement.textContent = option;
        select.appendChild(optionElement);
    });

    select.value = currentValue;
}

function applyFilters() {
    const search = document.getElementById('searchInput').value.toLowerCase();
    const section = document.getElementById('sectionFilter').value;
    const color = document.getElementById('colorFilter').value;
    const container = document.getElementById('containerFilter').value;

    filteredData = productionData.filter(item => {
        const matchesSearch = !search || Object.values(item).some(value => 
            String(value).toLowerCase().includes(search)
        );
        const matchesSection = !section || item.Sekcja === section;
        const matchesColor = !color || item.Kolor === color;
        const matchesContainer = !container || item.Pojemnik === container;

        return matchesSearch && matchesSection && matchesColor && matchesContainer;
    });

    renderTable();
    updateSummary();
}

// Настройка таблицы
function setupTable() {
    const tableHeaders = document.querySelectorAll('.sortable');
    tableHeaders.forEach(header => {
        header.addEventListener('click', function() {
            const column = this.dataset.column;
            handleSort(column);
        });
    });
}

function handleSort(column) {
    if (sortColumn === column) {
        sortDirection = sortDirection === 'asc' ? 'desc' : 'asc';
    } else {
        sortColumn = column;
        sortDirection = 'asc';
    }

    // Обновляем визуальные индикаторы сортировки
    document.querySelectorAll('.sortable').forEach(th => {
        th.classList.remove('sorted-asc', 'sorted-desc');
    });

    const currentHeader = document.querySelector(`[data-column="${column}"]`);
    currentHeader.classList.add(`sorted-${sortDirection}`);

    // Сортируем данные
    filteredData.sort((a, b) => {
        let aVal = a[column];
        let bVal = b[column];

        if (typeof aVal === 'number' && typeof bVal === 'number') {
            return sortDirection === 'asc' ? aVal - bVal : bVal - aVal;
        }

        aVal = String(aVal).toLowerCase();
        bVal = String(bVal).toLowerCase();

        if (sortDirection === 'asc') {
            return aVal < bVal ? -1 : aVal > bVal ? 1 : 0;
        } else {
            return aVal > bVal ? -1 : aVal < bVal ? 1 : 0;
        }
    });

    renderTable();
}

function renderTable() {
    const tbody = document.getElementById('dataTableBody');
    tbody.innerHTML = '';

    filteredData.forEach((record, index) => {
        const row = createTableRow(record, index);
        tbody.appendChild(row);
    });

    updateSummary();
}

function createTableRow(record, index) {
    const row = document.createElement('tr');
    row.innerHTML = `
        <td class="editable-cell" data-field="Nr" data-index="${index}">${record.Nr}</td>
        <td class="editable-cell" data-field="Sekcja" data-index="${index}">${record.Sekcja}</td>
        <td class="editable-cell" data-field="Mokre_netto" data-index="${index}">${record.Mokre_netto}</td>
        <td class="editable-cell" data-field="Suche_netto" data-index="${index}">${record.Suche_netto}</td>
        <td class="editable-cell" data-field="Kolor" data-index="${index}">${record.Kolor}</td>
        <td class="editable-cell" data-field="Pojemnik" data-index="${index}">${record.Pojemnik}</td>
        <td class="record-actions">
            <button class="action-btn action-btn--edit" onclick="editRecord(${index})">Изменить</button>
            <button class="action-btn action-btn--delete" onclick="deleteRecord(${index})">Удалить</button>
        </td>
    `;

    // Добавляем обработчики для редактирования ячеек
    row.querySelectorAll('.editable-cell').forEach(cell => {
        cell.addEventListener('click', function() {
            startCellEdit(this);
        });
    });

    return row;
}

function startCellEdit(cell) {
    if (currentEditingCell) return; // Уже редактируем другую ячейку

    currentEditingCell = cell;
    const originalValue = cell.textContent;
    const field = cell.dataset.field;
    const index = parseInt(cell.dataset.index);
    
    let input;
    if (field === 'Mokre_netto' || field === 'Suche_netto' || field === 'Nr') {
        input = document.createElement('input');
        input.type = 'number';
        input.className = 'cell-input';
        input.value = originalValue;
        input.min = field === 'Nr' ? '1' : '0';
        input.step = '0.1';
    } else {
        input = document.createElement('input');
        input.type = 'text';
        input.className = 'cell-input';
        input.value = originalValue;
    }

    cell.innerHTML = '';
    cell.appendChild(input);
    input.focus();
    input.select();

    function finishEdit() {
        const newValue = input.value.trim();
        const processedValue = (field === 'Mokre_netto' || field === 'Suche_netto' || field === 'Nr') 
            ? (newValue === '' ? 0 : parseFloat(newValue) || 0)
            : newValue;

        cell.textContent = processedValue;
        
        // Обновляем данные
        const recordIndex = productionData.findIndex((record, i) => 
            record === filteredData[index]
        );
        
        if (recordIndex !== -1) {
            const oldValue = productionData[recordIndex][field];
            productionData[recordIndex][field] = processedValue;
            filteredData[index][field] = processedValue;
            
            addToHistory(`Изменено поле ${field}: ${oldValue} → ${processedValue}`, 'edit');
            updateSummary();
            populateFilterOptions();
            updateTaskRecordOptions();
        }

        currentEditingCell = null;
    }

    input.addEventListener('blur', finishEdit);
    input.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            finishEdit();
        } else if (e.key === 'Escape') {
            cell.textContent = originalValue;
            currentEditingCell = null;
        }
    });
}

function updateSummary() {
    const totalWet = filteredData.reduce((sum, record) => sum + (parseFloat(record.Mokre_netto) || 0), 0);
    const totalDry = filteredData.reduce((sum, record) => sum + (parseFloat(record.Suche_netto) || 0), 0);

    document.getElementById('totalWet').innerHTML = `<strong>${totalWet.toFixed(1)}</strong>`;
    document.getElementById('totalDry').innerHTML = `<strong>${totalDry.toFixed(1)}</strong>`;
}

function editRecord(index) {
    const record = filteredData[index];
    editingRecordId = productionData.findIndex(r => r === record);
    
    document.getElementById('modalTitle').textContent = 'Редактировать запись';
    document.getElementById('recordNr').value = record.Nr;
    document.getElementById('recordSekcja').value = record.Sekcja;
    document.getElementById('recordMokre').value = record.Mokre_netto;
    document.getElementById('recordSuche').value = record.Suche_netto;
    document.getElementById('recordKolor').value = record.Kolor;
    document.getElementById('recordPojemnik').value = record.Pojemnik;
    
    document.getElementById('recordModal').classList.remove('hidden');
}

function deleteRecord(index) {
    if (confirm('Вы действительно хотите удалить эту запись?')) {
        const record = filteredData[index];
        const recordIndex = productionData.findIndex(r => r === record);
        
        if (recordIndex !== -1) {
            productionData.splice(recordIndex, 1);
            addToHistory(`Удалена запись: №${record.Nr}, ${record.Sekcja}`, 'delete');
            
            applyFilters();
            populateFilterOptions();
            updateTaskRecordOptions();
            updateAnalytics();
        }
    }
}

// Настройка модальных окон
function setupModals() {
    const recordModal = document.getElementById('recordModal');
    const taskModal = document.getElementById('taskModal');
    const addRecordBtn = document.getElementById('addRecordBtn');
    const addTaskBtn = document.getElementById('addTaskBtn');
    const saveBtn = document.getElementById('saveBtn');
    const cancelBtn = document.getElementById('cancelBtn');
    const saveTaskBtn = document.getElementById('saveTaskBtn');
    const cancelTaskBtn = document.getElementById('cancelTaskBtn');
    const closeModal = document.getElementById('closeModal');
    const closeTaskModal = document.getElementById('closeTaskModal');

    // Открытие модального окна для добавления записи
    addRecordBtn.addEventListener('click', function() {
        editingRecordId = null;
        document.getElementById('modalTitle').textContent = 'Добавить запись';
        document.getElementById('recordForm').reset();
        recordModal.classList.remove('hidden');
    });

    // Открытие модального окна для добавления задачи
    addTaskBtn.addEventListener('click', function() {
        document.getElementById('taskForm').reset();
        updateTaskRecordOptions();
        taskModal.classList.remove('hidden');
    });

    // Закрытие модальных окон
    closeModal.addEventListener('click', () => recordModal.classList.add('hidden'));
    closeTaskModal.addEventListener('click', () => taskModal.classList.add('hidden'));
    cancelBtn.addEventListener('click', () => recordModal.classList.add('hidden'));
    cancelTaskBtn.addEventListener('click', () => taskModal.classList.add('hidden'));

    // Сохранение записи
    saveBtn.addEventListener('click', function() {
        const form = document.getElementById('recordForm');
        if (form.checkValidity()) {
            saveRecord();
            recordModal.classList.add('hidden');
        } else {
            form.reportValidity();
        }
    });

    // Сохранение задачи
    saveTaskBtn.addEventListener('click', function() {
        const form = document.getElementById('taskForm');
        if (form.checkValidity()) {
            saveTask();
            taskModal.classList.add('hidden');
        } else {
            form.reportValidity();
        }
    });

    // Закрытие по клику вне модального окна
    window.addEventListener('click', function(e) {
        if (e.target === recordModal) {
            recordModal.classList.add('hidden');
        }
        if (e.target === taskModal) {
            taskModal.classList.add('hidden');
        }
    });

    // Закрытие модальных окон по нажатию Escape
    window.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            document.getElementById('recordModal')?.classList.add('hidden');
            document.getElementById('taskModal')?.classList.add('hidden');
        }
    });
}

function saveRecord() {
    const record = {
        Nr: parseInt(document.getElementById('recordNr').value),
        Sekcja: document.getElementById('recordSekcja').value,
        Mokre_netto: parseFloat(document.getElementById('recordMokre').value) || 0,
        Suche_netto: parseFloat(document.getElementById('recordSuche').value) || 0,
        Kolor: document.getElementById('recordKolor').value,
        Pojemnik: document.getElementById('recordPojemnik').value
    };

    if (editingRecordId !== null) {
        // Редактирование существующей записи
        productionData[editingRecordId] = record;
        addToHistory(`Изменена запись: №${record.Nr}, ${record.Sekcja}`, 'edit');
    } else {
        // Добавление новой записи
        productionData.push(record);
        addToHistory(`Добавлена запись: №${record.Nr}, ${record.Sekcja}`, 'add');
    }

    applyFilters();
    populateFilterOptions();
    updateTaskRecordOptions();
    updateAnalytics();
}

// Система задач
function setupTasks() {
    // Инициализация с примерными задачами
    tasks = [
        {
            id: 1,
            title: 'Проверить качество продукции секции Główna',
            description: 'Необходимо провести контроль качества всех записей в основной секции',
            status: 'new',
            recordId: null,
            createdAt: new Date().toISOString(),
            dueDate: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString().split('T')[0]
        },
        {
            id: 2,
            title: 'Обновить данные контейнеров',
            description: 'Провести инвентаризацию и обновить информацию о контейнерах',
            status: 'in-progress',
            recordId: null,
            createdAt: new Date().toISOString(),
            dueDate: new Date(Date.now() + 3 * 24 * 60 * 60 * 1000).toISOString().split('T')[0]
        }
    ];
    renderTasks();
    updateTaskRecordOptions();
}

function saveTask() {
    const task = {
        id: Date.now(),
        title: document.getElementById('taskTitle').value,
        description: document.getElementById('taskDescription').value,
        status: 'new',
        recordId: document.getElementById('taskRecord').value || null,
        createdAt: new Date().toISOString(),
        dueDate: document.getElementById('taskDueDate').value
    };

    tasks.push(task);
    addToHistory(`Создана задача: ${task.title}`, 'task');
    renderTasks();
    updateTaskStats();
}

function renderTasks() {
    const tasksList = document.getElementById('tasksList');
    tasksList.innerHTML = '';

    tasks.forEach(task => {
        const taskElement = createTaskElement(task);
        tasksList.appendChild(taskElement);
    });

    updateTaskStats();
}

function createTaskElement(task) {
    const taskDiv = document.createElement('div');
    taskDiv.className = 'task-item fade-in';
    
    const statusText = {
        'new': 'Новая',
        'in-progress': 'В работе',
        'completed': 'Завершена'
    };

    const isOverdue = task.dueDate && new Date(task.dueDate) < new Date() && task.status !== 'completed';
    const dueDateClass = isOverdue ? 'task-due-date overdue' : 'task-due-date';
    
    const linkedRecord = task.recordId ? productionData.find((r, i) => i.toString() === task.recordId) : null;
    const linkedRecordText = linkedRecord ? `Привязана к записи: №${linkedRecord.Nr}, ${linkedRecord.Sekcja}` : '';

    taskDiv.innerHTML = `
        <div class="task-header">
            <h4 class="task-title">${task.title}</h4>
            <span class="task-status task-status--${task.status}">${statusText[task.status]}</span>
        </div>
        <div class="task-description">${task.description}</div>
        <div class="task-meta">
            <div>
                ${task.dueDate ? `<span class="${dueDateClass}">Срок: ${formatDate(task.dueDate)}</span>` : ''}
                ${linkedRecordText ? `<br><small>${linkedRecordText}</small>` : ''}
            </div>
            <div class="task-actions">
                ${task.status !== 'completed' ? 
                    `<button class="action-btn action-btn--edit" onclick="changeTaskStatus(${task.id}, '${task.status === 'new' ? 'in-progress' : 'completed'}')">
                        ${task.status === 'new' ? 'Начать' : 'Завершить'}
                    </button>` : ''
                }
                <button class="action-btn action-btn--delete" onclick="deleteTask(${task.id})">Удалить</button>
            </div>
        </div>
    `;

    return taskDiv;
}

function changeTaskStatus(taskId, newStatus) {
    const task = tasks.find(t => t.id === taskId);
    if (task) {
        const oldStatus = task.status;
        task.status = newStatus;
        addToHistory(`Изменен статус задачи "${task.title}": ${oldStatus} → ${newStatus}`, 'task');
        renderTasks();
    }
}

function deleteTask(taskId) {
    if (confirm('Удалить задачу?')) {
        const taskIndex = tasks.findIndex(t => t.id === taskId);
        if (taskIndex !== -1) {
            const task = tasks[taskIndex];
            tasks.splice(taskIndex, 1);
            addToHistory(`Удалена задача: ${task.title}`, 'task');
            renderTasks();
        }
    }
}

function updateTaskStats() {
    const newCount = tasks.filter(t => t.status === 'new').length;
    const inProgressCount = tasks.filter(t => t.status === 'in-progress').length;
    const completedCount = tasks.filter(t => t.status === 'completed').length;

    document.getElementById('newTasksCount').textContent = newCount;
    document.getElementById('inProgressTasksCount').textContent = inProgressCount;
    document.getElementById('completedTasksCount').textContent = completedCount;
}

function updateTaskRecordOptions() {
    const select = document.getElementById('taskRecord');
    const currentValue = select.value;
    
    // Очищаем опции кроме первой
    while (select.children.length > 1) {
        select.removeChild(select.lastChild);
    }

    productionData.forEach((record, index) => {
        const option = document.createElement('option');
        option.value = index;
        option.textContent = `№${record.Nr} - ${record.Sekcja}`;
        select.appendChild(option);
    });

    select.value = currentValue;
}

// Экспорт данных
function setupExport() {
    const exportCsvBtn = document.getElementById('exportCsvBtn');
    const exportJsonBtn = document.getElementById('exportJsonBtn');
    const importBtn = document.getElementById('importBtn');
    const fileInput = document.getElementById('fileInput');
    const clearHistoryBtn = document.getElementById('clearHistoryBtn');

    exportCsvBtn.addEventListener('click', exportToCsv);
    exportJsonBtn.addEventListener('click', exportToJson);
    importBtn.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', handleFileImport);
    clearHistoryBtn.addEventListener('click', clearHistory);
}

function exportToCsv() {
    const headers = ['Nr', 'Sekcja', 'Mokre_netto', 'Suche_netto', 'Kolor', 'Pojemnik'];
    const csvContent = [
        headers.join(','),
        ...productionData.map(record => 
            headers.map(header => `"${record[header] || ''}"`).join(',')
        )
    ].join('\n');

    downloadFile(csvContent, 'production_data.csv', 'text/csv');
    addToHistory('Данные экспортированы в CSV', 'export');
}

function exportToJson() {
    const jsonContent = JSON.stringify({
        productionData,
        tasks,
        exportDate: new Date().toISOString()
    }, null, 2);

    downloadFile(jsonContent, 'production_data.json', 'application/json');
    addToHistory('Данные экспортированы в JSON', 'export');
}

function downloadFile(content, filename, contentType) {
    const blob = new Blob([content], { type: contentType });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
}

function handleFileImport(event) {
    const file = event.target.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = function(e) {
        try {
            const content = e.target.result;
            const lines = content.split('\n').filter(line => line.trim());
            
            if (lines.length < 2) {
                alert('Файл должен содержать заголовок и хотя бы одну строку данных');
                return;
            }

            const headers = lines[0].split(',').map(h => h.trim().replace(/"/g, ''));
            const expectedHeaders = ['Nr', 'Sekcja', 'Mokre_netto', 'Suche_netto', 'Kolor', 'Pojemnik'];
            
            const newData = [];
            for (let i = 1; i < lines.length; i++) {
                const values = lines[i].split(',').map(v => v.trim().replace(/"/g, ''));
                if (values.length >= expectedHeaders.length) {
                    const record = {};
                    expectedHeaders.forEach((header, index) => {
                        if (header === 'Nr' || header === 'Mokre_netto' || header === 'Suche_netto') {
                            record[header] = parseFloat(values[index]) || 0;
                        } else {
                            record[header] = values[index] || '';
                        }
                    });
                    newData.push(record);
                }
            }

            if (newData.length > 0) {
                if (confirm(`Импортировать ${newData.length} записей? Это заменит все существующие данные.`)) {
                    productionData = newData;
                    loadData();
                    addToHistory(`Импортированы данные из файла: ${newData.length} записей`, 'import');
                }
            } else {
                alert('Не удалось импортировать данные. Проверьте формат файла.');
            }
        } catch (error) {
            alert('Ошибка при импорте файла: ' + error.message);
        }
    };

    reader.readAsText(file);
    event.target.value = ''; // Очищаем input для повторного выбора того же файла
}

// История изменений
function addToHistory(action, type) {
    const historyItem = {
        action,
        type,
        timestamp: new Date().toISOString(),
        formattedTime: formatDateTime(new Date())
    };

    changeHistory.unshift(historyItem);
    
    // Ограничиваем историю 50 записями
    if (changeHistory.length > 50) {
        changeHistory = changeHistory.slice(0, 50);
    }

    renderHistory();
}

function renderHistory() {
    const historyList = document.getElementById('historyList');
    historyList.innerHTML = '';

    if (changeHistory.length === 0) {
        historyList.innerHTML = '<div class="history-item">История пуста</div>';
        return;
    }

    changeHistory.forEach(item => {
        const historyDiv = document.createElement('div');
        historyDiv.className = 'history-item';
        historyDiv.innerHTML = `
            <div class="history-action">${item.action}</div>
            <div class="history-time">${item.formattedTime}</div>
        `;
        historyList.appendChild(historyDiv);
    });
}

function clearHistory() {
    if (confirm('Очистить всю историю изменений?')) {
        changeHistory = [];
        renderHistory();
    }
}

// Аналитика и диаграммы
function updateAnalytics() {
    updateStatistics();
    updateCharts();
}

function updateStatistics() {
    const totalRecords = productionData.length;
    const totalWet = productionData.reduce((sum, record) => sum + (parseFloat(record.Mokre_netto) || 0), 0);
    const totalDry = productionData.reduce((sum, record) => sum + (parseFloat(record.Suche_netto) || 0), 0);
    const uniqueSections = new Set(productionData.map(record => record.Sekcja)).size;

    document.getElementById('totalRecords').textContent = totalRecords;
    document.getElementById('totalWetWeight').textContent = totalWet.toFixed(1);
    document.getElementById('totalDryWeight').textContent = totalDry.toFixed(1);
    document.getElementById('uniqueSections').textContent = uniqueSections;
}

function updateCharts() {
    updateColorChart();
    updateSectionChart();
    updateContainerChart();
}

function updateColorChart() {
    const ctx = document.getElementById('colorChart').getContext('2d');
    
    // Уничтожаем предыдущую диаграмму
    if (charts.colorChart) {
        charts.colorChart.destroy();
    }

    const colorData = {};
    productionData.forEach(record => {
        const color = record.Kolor || 'Не указан';
        colorData[color] = (colorData[color] || 0) + 1;
    });

    const colors = ['#1FB8CD', '#FFC185', '#B4413C', '#ECEBD5', '#5D878F'];

    charts.colorChart = new Chart(ctx, {
        type: 'pie',
        data: {
            labels: Object.keys(colorData),
            datasets: [{
                data: Object.values(colorData),
                backgroundColor: colors.slice(0, Object.keys(colorData).length),
                borderWidth: 2,
                borderColor: '#fff'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });
}

function updateSectionChart() {
    const ctx = document.getElementById('sectionChart').getContext('2d');
    
    if (charts.sectionChart) {
        charts.sectionChart.destroy();
    }

    const sectionData = {};
    productionData.forEach(record => {
        const section = record.Sekcja;
        if (!sectionData[section]) {
            sectionData[section] = { wet: 0, dry: 0 };
        }
        sectionData[section].wet += parseFloat(record.Mokre_netto) || 0;
        sectionData[section].dry += parseFloat(record.Suche_netto) || 0;
    });

    charts.sectionChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: Object.keys(sectionData),
            datasets: [
                {
                    label: 'Мокрый вес',
                    data: Object.values(sectionData).map(d => d.wet),
                    backgroundColor: '#1FB8CD',
                    borderColor: '#1FB8CD',
                    borderWidth: 1
                },
                {
                    label: 'Сухой вес',
                    data: Object.values(sectionData).map(d => d.dry),
                    backgroundColor: '#FFC185',
                    borderColor: '#FFC185',
                    borderWidth: 1
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}

function updateContainerChart() {
    const ctx = document.getElementById('containerChart').getContext('2d');
    
    if (charts.containerChart) {
        charts.containerChart.destroy();
    }

    const containerData = {};
    productionData.forEach(record => {
        const container = record.Pojemnik || 'Не указан';
        containerData[container] = (containerData[container] || 0) + 1;
    });

    const colors = ['#1FB8CD', '#FFC185', '#B4413C', '#ECEBD5', '#5D878F', '#DB4545'];

    charts.containerChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: Object.keys(containerData),
            datasets: [{
                data: Object.values(containerData),
                backgroundColor: colors.slice(0, Object.keys(containerData).length),
                borderWidth: 2,
                borderColor: '#fff'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });
}

// Вспомогательные функции
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('ru-RU');
}

function formatDateTime(date) {
    return date.toLocaleString('ru-RU');
}

function loadData() {
    filteredData = [...productionData];
    populateFilterOptions();
    renderTable();
    updateTaskRecordOptions();
    updateAnalytics();
}

/* === UX Pack shims === */
(function(){
  try { if (!Array.isArray(window.productionData)) window.productionData = window.productionData ? [].concat(window.productionData) : []; } catch(e){ window.productionData = []; }
  try { if (!Array.isArray(window.tasks)) window.tasks = []; } catch(e){ window.tasks = []; }
  try { if (!Array.isArray(window.changeHistory)) window.changeHistory = []; } catch(e){ window.changeHistory = []; }
  window.applyFilters = typeof window.applyFilters === 'function' ? window.applyFilters : function(){};
  window.renderTable = typeof window.renderTable === 'function' ? window.renderTable : function(){};
  window.updateAnalytics = typeof window.updateAnalytics === 'function' ? window.updateAnalytics : function(){};
  window.renderTasks = typeof window.renderTasks === 'function' ? window.renderTasks : function(){};
})();
