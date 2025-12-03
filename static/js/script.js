// File upload display
document.addEventListener('DOMContentLoaded', function() {
    // Handle file input display
    const fileInputs = document.querySelectorAll('input[type="file"]');
    fileInputs.forEach(input => {
        input.addEventListener('change', function() {
            const fileName = this.files[0] ? this.files[0].name : 'No file chosen';
            const displayElement = this.parentNode.querySelector('.file-name') || 
                                 this.nextElementSibling;
            if (displayElement) {
                displayElement.textContent = fileName;
            }
        });
    });
    
    // Form validation
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const requiredFields = this.querySelectorAll('[required]');
            let isValid = true;
            
            requiredFields.forEach(field => {
                if (!field.value.trim()) {
                    isValid = false;
                    field.style.borderColor = '#ef4444';
                    
                    // Add error message
                    let errorMsg = field.nextElementSibling;
                    if (!errorMsg || !errorMsg.classList.contains('error-msg')) {
                        errorMsg = document.createElement('div');
                        errorMsg.className = 'error-msg';
                        errorMsg.style.color = '#ef4444';
                        errorMsg.style.fontSize = '0.875rem';
                        errorMsg.style.marginTop = '0.25rem';
                        errorMsg.textContent = 'This field is required';
                        field.parentNode.appendChild(errorMsg);
                    }
                } else {
                    field.style.borderColor = '';
                    const errorMsg = field.nextElementSibling;
                    if (errorMsg && errorMsg.classList.contains('error-msg')) {
                        errorMsg.remove();
                    }
                }
            });
            
            if (!isValid) {
                e.preventDefault();
                showToast('Please fill all required fields', 'error');
            }
        });
    });
    
    // Multi-select improvements
    const multiSelects = document.querySelectorAll('select[multiple]');
    multiSelects.forEach(select => {
        // Add search functionality for large lists
        if (select.options.length > 10) {
            const wrapper = document.createElement('div');
            wrapper.style.position = 'relative';
            
            const searchInput = document.createElement('input');
            searchInput.type = 'text';
            searchInput.placeholder = 'Type to filter...';
            searchInput.style.width = '100%';
            searchInput.style.marginBottom = '0.5rem';
            searchInput.style.padding = '0.5rem';
            searchInput.style.border = '1px solid var(--border-color)';
            searchInput.style.borderRadius = '0.375rem';
            
            select.parentNode.insertBefore(wrapper, select);
            wrapper.appendChild(searchInput);
            wrapper.appendChild(select);
            
            searchInput.addEventListener('input', function() {
                const searchTerm = this.value.toLowerCase();
                Array.from(select.options).forEach(option => {
                    const text = option.textContent.toLowerCase();
                    option.style.display = text.includes(searchTerm) ? '' : 'none';
                });
            });
        }
    });
});

// Toast notification function
function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.style.position = 'fixed';
    toast.style.top = '20px';
    toast.style.right = '20px';
    toast.style.padding = '1rem 1.5rem';
    toast.style.borderRadius = '0.5rem';
    toast.style.backgroundColor = type === 'success' ? '#10b981' : '#ef4444';
    toast.style.color = 'white';
    toast.style.boxShadow = '0 4px 6px rgba(0, 0, 0, 0.1)';
    toast.style.zIndex = '10000';
    toast.style.transform = 'translateX(100%)';
    toast.style.transition = 'transform 0.3s ease';
    toast.textContent = message;
    
    document.body.appendChild(toast);
    
    // Animate in
    setTimeout(() => {
        toast.style.transform = 'translateX(0)';
    }, 10);
    
    // Remove after 3 seconds
    setTimeout(() => {
        toast.style.transform = 'translateX(100%)';
        setTimeout(() => {
            document.body.removeChild(toast);
        }, 300);
    }, 3000);
}

// Auto-suggest for subjects
document.addEventListener('DOMContentLoaded', function() {
    const subjectsInput = document.getElementById('subjects_taught');
    if (subjectsInput) {
        const subjects = [
            "Mathematics", "Physics", "Chemistry", "Biology", "English", "Hindi",
            "Bengali", "History", "Geography", "Political Science", "Economics",
            "Computer Science", "Information Technology", "Accountancy", "Business Studies",
            "Physical Education", "Sanskrit", "French", "German", "Psychology", "Sociology"
        ];
        
        let datalist = document.createElement('datalist');
        datalist.id = 'subjects-list';
        subjects.forEach(subject => {
            let option = document.createElement('option');
            option.value = subject;
            datalist.appendChild(option);
        });
        
        document.body.appendChild(datalist);
        subjectsInput.setAttribute('list', 'subjects-list');
    }
});