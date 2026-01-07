from models import Transaction
import statistics

def get_sender_behavior(sender_id):
    txns = Transaction.query.filter_by(sender_id=sender_id).all()

    if len(txns) < 3:
        return None  # Not enough history

    amounts = [t.amount for t in txns]
    hours = [t.timestamp.hour for t in txns if t.timestamp]

    return {
        "avg_amount": statistics.mean(amounts),
        "std_amount": statistics.stdev(amounts) if len(amounts) > 1 else 0,
        "max_amount": max(amounts),
        "common_hours": set(hours),
        "txn_count": len(txns)
    }
