export default function RechargeSummary({ summary, confirmed, onConfirm, onChange, busy }) {
  const demo = summary.mode === "demo";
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
      {!confirmed && (
        <div className="row">
          <button type="button" className="btn btn-primary" onClick={onConfirm} disabled={busy}>Confirm ₹{summary.amount}</button>
          <button type="button" className="btn" onClick={onChange} disabled={busy}>Change plan</button>
        </div>
      )}
      {confirmed && <p className="ok">Confirmed. Choose how to continue below.</p>}
    </section>
  );
}
