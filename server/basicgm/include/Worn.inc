// ============================================================================
//  Worn.inc [v23ap] : OBJETS 3D PORTES (modeles de l'APK)
//    /sac    : sac de livreur carre rouge dans le dos   (modele 3026 remplace par assets/models/sac_livreur)
//    /gilet  : gilet pare-balles bombe sur le torse     (modele 1242 remplace par assets/models/gilet_pb)
//  Les 2 modeles sont dessines dans le repere de l'os "colonne" (bone 1) : offset 0 / rotation 0 = bonne place.
//  /ajuste <sac|gilet> x y z rx ry rz [sx sy sz]  (staff 4+) : reglage en direct pour TOUS (memoire, jusqu'au redemarrage).
// ============================================================================
#define WORN_SLOT_SAC      4
#define WORN_SLOT_VEST     5
#define WORN_MODEL_SAC     3026
#define WORN_MODEL_VEST    1242
#define WORN_COL           0x66CCFFFF

new g_WornOn[MAX_PLAYERS][2];                                   // [0] sac, [1] gilet
new Float:g_WornAdj[2][9] = {{0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0}, {0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0}};

stock Worn_Apply(playerid, w)
{
	new slot = w ? WORN_SLOT_VEST : WORN_SLOT_SAC, model = w ? WORN_MODEL_VEST : WORN_MODEL_SAC;
	if (IsPlayerAttachedObjectSlotUsed(playerid, slot)) RemovePlayerAttachedObject(playerid, slot);
	if (!g_WornOn[playerid][w]) return 1;
	SetPlayerAttachedObject(playerid, slot, model, 1, g_WornAdj[w][0], g_WornAdj[w][1], g_WornAdj[w][2], g_WornAdj[w][3], g_WornAdj[w][4], g_WornAdj[w][5], g_WornAdj[w][6], g_WornAdj[w][7], g_WornAdj[w][8]);
	return 1;
}

stock Worn_OnConnect(playerid) { g_WornOn[playerid][0] = 0; g_WornOn[playerid][1] = 0; return 1; }

stock Worn_OnSpawn(playerid)
{
	if (g_WornOn[playerid][0]) Worn_Apply(playerid, 0);
	if (g_WornOn[playerid][1]) Worn_Apply(playerid, 1);
	return 1;
}

stock Worn_OnCommand(playerid, const cmdtext[])
{
	new w = -1;
	if (!strcmp(cmdtext, "/sac", true)) w = 0;
	else if (!strcmp(cmdtext, "/gilet", true)) w = 1;
	if (w != -1)
	{
		g_WornOn[playerid][w] = !g_WornOn[playerid][w];
		Worn_Apply(playerid, w);
		if (g_WornOn[playerid][w]) SendClientMessage(playerid, WORN_COL, w ? "Gilet pare-balles equipe. /gilet pour l'enlever." : "Sac de livreur equipe. /sac pour l'enlever.");
		else SendClientMessage(playerid, WORN_COL, w ? "Gilet retire." : "Sac retire.");
		return 1;
	}
	if (!strcmp(cmdtext, "/ajuste", true, 7))
	{
		if (Admin_Level(playerid) < 4) return 0;
		new idx = 8, k, Float:v[9], s;
		if (!strcmp(cmdtext[idx], "sac", true, 3)) { s = 0; idx += 3; }
		else if (!strcmp(cmdtext[idx], "gilet", true, 5)) { s = 1; idx += 5; }
		else return SendClientMessage(playerid, WORN_COL, "Utilisation : /ajuste <sac|gilet> x y z rx ry rz [sx sy sz]"), 1;
		for (k = 0; k < 9; k++) v[k] = g_WornAdj[s][k];
		for (k = 0; k < 9; k++)
		{
			while (cmdtext[idx] == ' ') idx++;
			if (!cmdtext[idx]) break;
			v[k] = floatstr(cmdtext[idx]);
			while (cmdtext[idx] && cmdtext[idx] != ' ') idx++;
		}
		for (k = 0; k < 9; k++) g_WornAdj[s][k] = v[k];
		for (new i = 0; i < MAX_PLAYERS; i++) if (IsPlayerConnected(i) && g_WornOn[i][s]) Worn_Apply(i, s);
		new m[144];
		format(m, sizeof m, "%s : %.3f %.3f %.3f | %.1f %.1f %.1f | %.2f %.2f %.2f", s ? ("gilet") : ("sac"), v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8]);
		SendClientMessage(playerid, WORN_COL, m);
		return 1;
	}
	return 0;
}
