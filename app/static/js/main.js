document.addEventListener('DOMContentLoaded', () => {
    // Скрываем алерты через 3 секунды
    const alerts = document.querySelectorAll('.alert-msg');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.display = 'none';
        }, 3000);
    });
});