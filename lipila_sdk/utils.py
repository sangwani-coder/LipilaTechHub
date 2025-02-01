from .models import Collection

def update_transaction_status(reference, status_update):
    """Update the status of a transaction based on the reference and status update."""
    transaction = Transaction.objects.filter(reference=reference).first()

    if transaction:
        transaction.status = "successful" if status_update == "SUCCESSFUL" else "failed"
        transaction.save()
        return {"message": "Collection status updated successfully."}, 200
    else:
        return {"error": "Collection not found."}, 404