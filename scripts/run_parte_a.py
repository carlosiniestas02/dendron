import json
from pathlib import Path

from geo.analisis import (
    analizar_finca,
    evaluar_finca_dudosa,
    evaluar_parcela_referencia,
)

LOS_PINAREJOS_WKT = (
    "POLYGON ((577778.48 4455865.50, 578228.48 4455865.50, "
    "578228.48 4456065.50, 578008.48 4456065.50, "
    "578008.48 4456265.50, 577778.48 4456265.50, "
    "577778.48 4455865.50))"
)
LOS_PINAREJOS_CRS = "EPSG:23030"

FINCA_DUDOSA_WKT = (
    "POLYGON ((578000 4456000, 578300 4456300, "
    "578300 4456000, 578000 4456300, 578000 4456000))"
)


def main() -> None:
    analisis = analizar_finca(
        nombre="Los Pinarejos",
        wkt_text=LOS_PINAREJOS_WKT,
        crs=LOS_PINAREJOS_CRS,
    )

    parcelas_json = [
        {
            "refcat": p.refcat,
            "ha_dentro": p.ha_dentro,
            "pct_finca": p.pct_finca,
            "pct_parcela": p.pct_parcela,
        }
        for p in analisis.parcelas
    ]

    otras_parcelas = {
        "27023A14100219": evaluar_parcela_referencia("27023A14100219"),
        "38043A01700438": evaluar_parcela_referencia("38043A01700438"),
    }

    finca_dudosa = evaluar_finca_dudosa(FINCA_DUDOSA_WKT, crs=None)

    resultado = {
        "superficie_ha": analisis.superficie_ha,
        "parcelas": parcelas_json,
        "otras_parcelas": otras_parcelas,
        "finca_dudosa": finca_dudosa,
    }

    out_path = Path("resultados.json")
    out_path.write_text(json.dumps(resultado, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Generado {out_path.resolve()} correctamente.")


if __name__ == "__main__":
    main()