// Confirm delete action
function confirmDelete(itemType) {
    return confirm(`Are you sure you want to delete this ${itemType}? This action cannot be undone.`);
}

// Toggle policy rule fields based on selected rule type
function togglePolicyFields() {
    const ruleType = document.getElementById('rule_type');
    if (!ruleType) return;
    
    const selectedType = ruleType.value;
    const fieldTypes = ['ip', 'time', 'device'];
    
    fieldTypes.forEach(type => {
        const fieldDiv = document.getElementById(type + '-fields');
        if (fieldDiv) {
            fieldDiv.style.display = (selectedType === type) ? 'block' : 'none';
        }
    });
}

// Multi-select dropdown functions for policies
function togglePolicyDropdown() {
    const options = document.getElementById('policy_options');
    if (options) {
        options.style.display = options.style.display === 'none' ? 'block' : 'none';
    }
}

function updatePolicyDisplay() {
    const display = document.getElementById('policy_display');
    if (!display) return;
    
    const checkboxes = document.querySelectorAll('input[name="policy_ids"]:checked');
    const selectedText = display.querySelector('.selected-text');
    
    if (!selectedText) return;
    
    if (checkboxes.length === 0) {
        selectedText.textContent = 'Select policies...';
    } else if (checkboxes.length === 1) {
        const label = checkboxes[0].closest('label').querySelector('span');
        selectedText.textContent = label ? label.textContent : '1 policy selected';
    } else {
        selectedText.textContent = `${checkboxes.length} policies selected`;
    }
}

// Close dropdown when clicking outside
document.addEventListener('click', function(event) {
    const dropdown = document.querySelector('.multi-select-dropdown');
    if (dropdown && !dropdown.contains(event.target)) {
        const options = document.getElementById('policy_options');
        if (options) {
            options.style.display = 'none';
        }
    }
});

// Initialize policy fields on page load
document.addEventListener('DOMContentLoaded', function() {
    togglePolicyFields();
    
    // Re-bind on change if rule_type select exists
    const ruleTypeSelect = document.getElementById('rule_type');
    if (ruleTypeSelect) {
        ruleTypeSelect.addEventListener('change', togglePolicyFields);
    }
    
    // Initialize policy display on page load
    updatePolicyDisplay();
});

