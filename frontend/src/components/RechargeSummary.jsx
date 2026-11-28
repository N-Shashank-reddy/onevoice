export default function RechargeSummary({ summary, confirmed, onConfirm, onChange, busy }) {
  const demo = summary.mode === "demo";
  if (confirmed) {  // once confirmed, shrink to one line so the payment buttons stay in view on a phone
    return (
      <section className={`card summary summary-compact ${demo ? "is-demo" : "is-real"}`} aria-label="Payment summary">
        <p className="compact-line"><strong className="amt">₹{summary.amount}</strong> {summary.plan_name} · {summary.validity_days} days · {summary.account_ref}</p>
        <p className="disclosure">{summary.disclosure}</p>
        <p className="muted">{summary.data_notice}</p>
      </section>
    );
  }
  return (
    <section className={`card summary ${demo ? "is-demo" : "is-real"}`} aria-label="Payment summary">
      <h2>Review before you pay</h2>
      <dl>
        <dt>Service</dt><dd>{summary.service}</dd>
        <dt>Account</dt><dd>{summary.account_ref} ({summary.account_name})</dd>
        <dt>Plan</dt><dd>{summary.plan_name}, {summary.validity_days} days</dd>
        <dt>Amount</dt><dd className="amt">₹{summary.amount}</dd>
        {summary.payee && (<><dt>Pay to</dt><dd>{summary.payee.name} ({summary.payee.vpa})</dd></>)}
      </dl>
      <p className="disclosure">{summary.disclosure}</p>
      <p className="muted">{summary.data_notice}</p>
      <div className="row">
        <button type="button" className="btn btn-primary" onClick={onConfirm} disabled={busy}>Confirm ₹{summary.amount}</button>
        <button type="button" className="btn" onClick={onChange} disabled={busy}>Change plan</button>
      </div>
    </section>
  );
}
