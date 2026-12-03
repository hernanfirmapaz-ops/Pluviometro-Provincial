import { Gauge } from "../lib/api";
import { byClient, hasClients } from "../lib/clients";

/** Selector de punto de medición; si hay clientes cargados, agrupado por cliente (D55). */
export default function GaugeSelect({ label, gauges, value, onChange }:
  { label: string; gauges: Gauge[]; value: string; onChange: (id: string) => void }) {
  const opt = (x: Gauge) => <option key={x.id} value={x.id}>{x.name} ({x.code}) · {x.establishment_name}</option>;
  return (
    <label>{label}<select value={value} onChange={(e) => onChange(e.target.value)}>
      {hasClients(gauges)
        ? byClient(gauges).map((grp) => <optgroup key={grp.client} label={grp.client}>{grp.gauges.map(opt)}</optgroup>)
        : gauges.map((x) => <option key={x.id} value={x.id}>{x.name} ({x.code})</option>)}
    </select></label>);
}
