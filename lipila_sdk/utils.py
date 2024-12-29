from .models import Transaction

def update_transaction_status(reference, status_update):
    """Update the status of a transaction based on the reference and status update."""
    transaction = Transaction.objects.filter(reference=reference).first()

    if transaction:
        transaction.status = "SUCCESSFUL" if status_update == "SUCCESSFUL" else "FAILED"
        transaction.save()
        return {"message": "Transaction status updated successfully."}, 200
    else:
        return {"error": "Transaction not found."}, 404