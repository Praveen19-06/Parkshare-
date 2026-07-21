// Dashboard Delete Functionality

let deleteType = null; // 'booking' or 'rental'
let deleteId = null;

document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.js-delete-booking').forEach((button) => {
        button.addEventListener('click', function () {
            const bookingId = Number(this.dataset.bookingId);
            if (bookingId) {
                confirmDeleteBooking(bookingId);
            }
        });
    });

    document.querySelectorAll('.js-delete-rental').forEach((button) => {
        button.addEventListener('click', function () {
            const slotId = Number(this.dataset.slotId);
            if (slotId) {
                confirmDeleteRental(slotId);
            }
        });
    });

    const cancelDeleteBtn = document.getElementById('cancelDeleteBtn');
    const confirmDeleteBtn = document.getElementById('confirmDeleteBtn');

    if (cancelDeleteBtn) {
        cancelDeleteBtn.addEventListener('click', closeDeleteModal);
    }

    if (confirmDeleteBtn) {
        confirmDeleteBtn.addEventListener('click', executeDelete);
    }
});

function confirmDeleteBooking(bookingId) {
    deleteType = 'booking';
    deleteId = bookingId;
    document.getElementById('modalMessage').textContent = 
        'Are you sure you want to delete this record? This action cannot be undone.';
    document.getElementById('deleteModal').classList.add('active');
}

function confirmDeleteRental(slotId) {
    deleteType = 'rental';
    deleteId = slotId;
    document.getElementById('modalMessage').textContent = 
        'Are you sure you want to delete this record? This action cannot be undone.';
    document.getElementById('deleteModal').classList.add('active');
}

function closeDeleteModal() {
    document.getElementById('deleteModal').classList.remove('active');
    deleteType = null;
    deleteId = null;
}

async function executeDelete() {
    if (!deleteType || !deleteId) {
        return;
    }

    const endpoint = deleteType === 'booking' 
        ? `/delete-booking/${deleteId}` 
        : `/delete-rental/${deleteId}`;
    
    try {
        const response = await fetch(endpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });

        const data = await response.json();

        if (response.ok) {
            // Remove the card from DOM
            if (deleteType === 'booking') {
                const card = document.querySelector(`[data-booking-id="${deleteId}"]`);
                if (card) {
                    const parentList = card.closest('.bookings-list, .history-list');
                    card.style.transition = 'all 0.3s ease';
                    card.style.opacity = '0';
                    card.style.transform = 'scale(0.8)';
                    setTimeout(() => {
                        card.remove();

                        if (parentList && !parentList.querySelector('.booking-card')) {
                            if (parentList.classList.contains('bookings-list')) {
                                parentList.innerHTML = `
                                    <div class="empty-state">
                                        <p>No bookings yet</p>
                                        <a href="/book-parking" class="btn btn-primary">Find Parking</a>
                                    </div>
                                `;
                            } else {
                                parentList.innerHTML = `
                                    <div class="empty-state">
                                        <p>No completed bookings yet</p>
                                    </div>
                                `;
                            }
                        }
                    }, 300);
                }
            } else {
                const card = document.querySelector(`[data-slot-id="${deleteId}"]`);
                if (card) {
                    card.style.transition = 'all 0.3s ease';
                    card.style.opacity = '0';
                    card.style.transform = 'scale(0.8)';
                    setTimeout(() => {
                        card.remove();
                        
                        // Check if list is empty
                        const rentalsList = document.querySelector('.rentals-list');
                        if (!rentalsList.querySelector('.rental-card')) {
                            rentalsList.innerHTML = `
                                <div class="empty-state">
                                    <p>No parking spaces listed yet</p>
                                    <a href="/rent-parking" class="btn btn-primary">List Your Space</a>
                                </div>
                            `;
                        }
                    }, 300);
                }
            }

            closeDeleteModal();
        } else {
            alert(data.error || 'Failed to delete this record. Please try again.');
            closeDeleteModal();
        }
    } catch (error) {
        alert('An error occurred while deleting the record. Please try again.');
        closeDeleteModal();
    }
}

// Close modal when clicking outside
document.addEventListener('click', function(event) {
    const modal = document.getElementById('deleteModal');
    if (event.target === modal) {
        closeDeleteModal();
    }
});

// Close modal with Escape key
document.addEventListener('keydown', function(event) {
    if (event.key === 'Escape') {
        closeDeleteModal();
    }
});
