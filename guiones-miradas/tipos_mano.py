# -*- coding: utf-8 -*-
"""El tipo de casa de cada manzana, puesto a ojo mirando tres fotos de cada una (hoja `manzanas_NN`). Las que no salen aqui van por ano, plantas y tamano."""
TIPOS = {
 "adosada_baja": "29731 29732 29733 29735 29737 29746 30733 30752 30757 30769 31744 31748 31753 31759 31763 31767 31769 31779 31786 31793 32741 32753 32768 32791 33794 33806 33819 37785 37794 38783 38797 39781 39789",
 "chimenea_alta": "32764 32775 33785 35773 35789 35799 36782 36788 33779",
 "dos_plantas": "34747 35756 35758 36753",
 "dos_plantas_blanca": "35763",
 "duplex_arcos": "32751",
 "duplex_contraventanas": "32727",
 "duplex_frontones": "36796",
 "adosada_rueda": "33732",
 "adosada_torretas": "33737",
 "bungalo_piedra": "36776 37772 37777 37778 38763",
 "bungalo_alero": "38766 39764 39777 40742 38734",
 "casa_ochavo": "35739 36722 36749",
 "casa_grande_blanca": "37724 38722 38728 38742 39741 40733 40735 40755 38715 39724",
 "casa_ventana_azul": "37758 35729 36736",
 "duplex_90": "35769 38795 38814 38818 38827 39797 39816 33713",
 "chalet_90": "39801 40792 40797 40801 40805 40809 41812 40778",
 "duplex_80": "40779 41763 41781",
 "moderna": "33744 33777 34776 34763 33761 32758 34774",
 "rural": "00190 00180 00230 30035 30036 LS340 AL180 33878 33866 33867 32864 32871 31877 34874 34864",
 "bloque": "39778 37762",
 "suelta": "35714",
}
DE = {m: t for t, l in TIPOS.items() for m in l.split()}


def tipo(ref, ano=None, plantas=1, area=100, uso=None):
    t = DE.get(ref[:5])
    if t and not (t not in ("moderna", "rural") and (ano or 0) >= 2015):      # una casa nueva en medio de una promocion vieja
        return t
    if (ano or 0) >= 2008 and area < 450:
        return "moderna"
    if uso and uso != "residential" and uso != "agriculture":
        return "servicios"
    if plantas >= 3 and area > 200:
        return "bloque"
    if (ano or 0) >= 1990:
        return "duplex_90" if area < 110 or area > 220 else "chalet_90"
    return t or ("rural" if (ano or 0) < 1975 else "suelta")
