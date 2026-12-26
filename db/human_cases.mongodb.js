// Cases sent to a human, urgent ones first.
db.decisions.find({ sent_to_human: true }).sort({ urgent: -1, created_at: 1 })
