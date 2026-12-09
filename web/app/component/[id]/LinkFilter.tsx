export default function LinkFilter({ options, value, from, clearHref }: {
  options: [string, string][]; value: string[]; from?: string; clearHref: string;
}) {
  const label = value.length ? options.filter(([v]) => value.includes(v)).map(([, l]) => l.replace(/ \(.*/, "")).join(", ") : "All relations";
  return (
    <form className="filters">
      {from && <input type="hidden" name="from" value={from} />}
      <div className="multiselect">
        <span>Relation types</span>
        <details>
          <summary>{label}</summary>
          <div className="menu">
            {options.map(([v, l]) => (
              <label key={v}><input type="checkbox" name="link" value={v} defaultChecked={value.includes(v)} /> {l}</label>
            ))}
            <div className="actions"><button>Apply</button> <a href={clearHref}>Clear</a></div>
          </div>
        </details>
      </div>
    </form>
  );
}
