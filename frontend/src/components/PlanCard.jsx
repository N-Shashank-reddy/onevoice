const SHOW = 4;

export default function PlanCard({ plan, selected, onSelect, disabled, lang }) {
  const key = lang === "kn-en" ? "kn" : lang === "te-en" ? "te" : "en";
  const channels = plan.channels.slice(0, SHOW).map((c) => c[key] || c.en);
  return (
    <button type="button" className={`plan ${selected ? "plan-selected" : ""}`} onClick={() => onSelect(plan)} disabled={disabled} aria-pressed={selected}>
      <span className="plan-amt">₹{plan.amount}</span>
      <span className="plan-meta">
        <strong>
          {plan.months === 1 ? "1 month" : `${plan.months} months`} · {plan.hd ? "HD" : "Regular"}
          <span className="plan-region"> · {plan.region === "kannada" ? "Kannada" : "Telugu"} pack</span>
        </strong>
        <span>{plan.validity_days} days validity</span>
        <span className="plan-ch" lang={key === "en" ? undefined : key}>{channels.join(", ")} …</span>
        {plan.saving > 0 && <span className="plan-save">Saves ₹{plan.saving} vs month-by-month</span>}
      </span>
      <span className="plan-tag">Sample demo plan · sample channel list</span>
    </button>
  );
}
