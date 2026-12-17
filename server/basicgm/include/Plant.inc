// [v23ao] Plantations d'herbe : le staff cree des parcelles (/plantation creer),
// les joueurs plantent (/planter), 5 min plus tard recoltent (/recolter) -> "herbe" dans l'inventaire.
#define PLANT_MAX        40
#define PLANT_GROW_SEC   300
#define PLANT_RANGE      3.0
#define PLANT_COL        0x7FD36BFF
#define PLANT_COL_ERR    0xFF5A63FF

new DB:g_PlantDB;
new g_PlUsed[PLANT_MAX], g_PlId[PLANT_MAX], g_PlObj[PLANT_MAX], g_PlStart[PLANT_MAX];
new Float:g_PlPos[PLANT_MAX][3];
new g_PlBusy[MAX_PLAYERS];

stock Plant_OnInit()
{
	g_PlantDB = db_open("crestwood_plants.db");
	if (g_PlantDB == DB:0) return 0;
	db_free_result(db_query(g_PlantDB, "CREATE TABLE IF NOT EXISTS plant_spots (id INTEGER PRIMARY KEY AUTOINCREMENT, x REAL, y REAL, z REAL)"));
	new DBResult:r = db_query(g_PlantDB, "SELECT id, x, y, z FROM plant_spots LIMIT 40"), f[24], n = 0;
	for (new i = 0; i < db_num_rows(r) && n < PLANT_MAX; i++, db_next_row(r))
	{
		db_get_field(r, 0, f, sizeof f); g_PlId[n] = strval(f);
		db_get_field(r, 1, f, sizeof f); g_PlPos[n][0] = floatstr(f);
		db_get_field(r, 2, f, sizeof f); g_PlPos[n][1] = floatstr(f);
		db_get_field(r, 3, f, sizeof f); g_PlPos[n][2] = floatstr(f);
		g_PlUsed[n] = 1; g_PlObj[n] = INVALID_OBJECT_ID; g_PlStart[n] = 0;
		n++;
	}
	db_free_result(r);
	printf("[PLANTATIONS] %d parcelle(s).", n);
	return 1;
}

stock Plant_Near(playerid)
{
	for (new i = 0; i < PLANT_MAX; i++)
	{
		if (!g_PlUsed[i]) continue;
		if (GetPlayerDistanceFromPoint(playerid, g_PlPos[i][0], g_PlPos[i][1], g_PlPos[i][2]) <= PLANT_RANGE) return i;
	}
	return -1;
}

// [v23ao] bouton d'interaction a l'ecran : 230 Planter / 231 Ca pousse / 232 Recolter
stock Plant_InteractKey(playerid)
{
	if (g_PlBusy[playerid] || GetPlayerVirtualWorld(playerid) != 0 || GetPlayerState(playerid) != PLAYER_STATE_ONFOOT) return 0;
	new i = Plant_Near(playerid);
	if (i == -1) return 0;
	if (!g_PlStart[i]) return 230;
	if (gettime() - g_PlStart[i] < PLANT_GROW_SEC) return 231;
	return 232;
}

stock Plant_Do(playerid)
{
	new i = Plant_Near(playerid), q[90];
	if (i == -1 || g_PlBusy[playerid]) return 0;
	if (!g_PlStart[i])
	{
		g_PlBusy[playerid] = 1;
		TogglePlayerControllable(playerid, 0);
		ApplyAnimation(playerid, "BOMBER", "BOM_Plant_Loop", 4.1, 1, 0, 0, 0, 0, 1);
		SetTimerEx("Plant_Planted", 4000, false, "ii", playerid, i);
		return 1;
	}
	new left = PLANT_GROW_SEC - (gettime() - g_PlStart[i]);
	if (left > 0)
	{
		format(q, sizeof q, "Ca pousse encore : reviens dans %d min %d s.", left / 60, left % 60);
		SendClientMessage(playerid, PLANT_COL_ERR, q);
		return 1;
	}
	g_PlBusy[playerid] = 1;
	TogglePlayerControllable(playerid, 0);
	ApplyAnimation(playerid, "BOMBER", "BOM_Plant_Loop", 4.1, 1, 0, 0, 0, 0, 1);
	SetTimerEx("Plant_Harvested", 4000, false, "ii", playerid, i);
	return 1;
}

forward Plant_Planted(playerid, i);
public Plant_Planted(playerid, i)
{
	g_PlBusy[playerid] = 0;
	if (i < 0 || i >= PLANT_MAX || !g_PlUsed[i]) return 0;
	if (IsPlayerConnected(playerid)) { TogglePlayerControllable(playerid, 1); ClearAnimations(playerid); }
	g_PlStart[i] = gettime();
	if (g_PlObj[i] != INVALID_OBJECT_ID) DestroyObject(g_PlObj[i]);
	// la plante sort de terre pendant 5 min (elle monte de 70 cm)
	g_PlObj[i] = CreateObject(806, g_PlPos[i][0], g_PlPos[i][1], g_PlPos[i][2] - 1.6, 0.0, 0.0, 0.0, 150.0);
	MoveObject(g_PlObj[i], g_PlPos[i][0], g_PlPos[i][1], g_PlPos[i][2] - 0.9, 0.7 / float(PLANT_GROW_SEC));
	if (IsPlayerConnected(playerid)) SendClientMessage(playerid, PLANT_COL, "Plantation : graine plantee. Reviens dans 5 minutes pour recolter.");
	return 1;
}

forward Plant_Harvested(playerid, i);
public Plant_Harvested(playerid, i)
{
	g_PlBusy[playerid] = 0;
	if (IsPlayerConnected(playerid)) { TogglePlayerControllable(playerid, 1); ClearAnimations(playerid); }
	if (i < 0 || i >= PLANT_MAX || !g_PlUsed[i] || !g_PlStart[i]) return 0;
	g_PlStart[i] = 0;
	if (g_PlObj[i] != INVALID_OBJECT_ID) { DestroyObject(g_PlObj[i]); g_PlObj[i] = INVALID_OBJECT_ID; }
	if (!IsPlayerConnected(playerid)) return 0;
	new qty = 3 + random(6), have = Inv_GetQty(playerid, "herbe"), msg[80];
	Inv_SetQty(playerid, "herbe", (have + qty > INV_MAX_QTY) ? INV_MAX_QTY : have + qty);
	format(msg, sizeof msg, "Plantation : tu recoltes %dx herbe (dans ton inventaire).", qty);
	SendClientMessage(playerid, PLANT_COL, msg);
	return 1;
}

stock Plant_OnCommand(playerid, const cmdtext[])
{
	if (!strcmp(cmdtext, "/tphopital", true))
	{
		if (Admin_Level(playerid) < 1) return 0;
		SetPlayerInterior(playerid, 0); SetPlayerVirtualWorld(playerid, 0);
		SetPlayerPos(playerid, 1172.03, -1323.09, 14.4562);
		SendClientMessage(playerid, PLANT_COL, "Tu es a l'hopital All Saints.");
		return 1;
	}
	if (!strcmp(cmdtext, "/plantation", true, 11))
	{
		if (Admin_Level(playerid) < 4) return 0;
		new sub[16];
		sub[0] = 0;
		if (cmdtext[11] == ' ') strcat(sub, cmdtext[12], sizeof sub);
		if (!strcmp(sub, "creer", true))
		{
			new n = -1;
			for (new i = 0; i < PLANT_MAX; i++) if (!g_PlUsed[i]) { n = i; break; }
			if (n == -1) return SendClientMessage(playerid, PLANT_COL_ERR, "Plantations : maximum atteint."), 1;
			new Float:x, Float:y, Float:z, q[120], DBResult:r, f[12];
			GetPlayerPos(playerid, x, y, z);
			format(q, sizeof q, "INSERT INTO plant_spots (x, y, z) VALUES (%.3f, %.3f, %.3f)", x, y, z);
			db_free_result(db_query(g_PlantDB, q));
			r = db_query(g_PlantDB, "SELECT last_insert_rowid()");
			db_get_field(r, 0, f, sizeof f); db_free_result(r);
			g_PlId[n] = strval(f); g_PlPos[n][0] = x; g_PlPos[n][1] = y; g_PlPos[n][2] = z;
			g_PlUsed[n] = 1; g_PlObj[n] = INVALID_OBJECT_ID; g_PlStart[n] = 0;
			format(q, sizeof q, "Plantation #%d creee ici. Les joueurs auront le bouton Planter en arrivant dessus.", g_PlId[n]);
			return SendClientMessage(playerid, PLANT_COL, q), 1;
		}
		if (!strcmp(sub, "liste", true))
		{
			new c = 0, q[100];
			for (new i = 0; i < PLANT_MAX; i++)
			{
				if (!g_PlUsed[i]) continue;
				format(q, sizeof q, "Plantation #%d : %.0f, %.0f, %.0f%s", g_PlId[i], g_PlPos[i][0], g_PlPos[i][1], g_PlPos[i][2], g_PlStart[i] ? " (plantee)" : "");
				SendClientMessage(playerid, PLANT_COL, q); c++;
			}
			if (!c) SendClientMessage(playerid, PLANT_COL, "Aucune plantation. /plantation creer");
			return 1;
		}
		if (!strcmp(sub, "suppr", true, 5))
		{
			new id = strval(sub[5]), q[80];
			for (new i = 0; i < PLANT_MAX; i++)
			{
				if (!g_PlUsed[i] || g_PlId[i] != id) continue;
				if (g_PlObj[i] != INVALID_OBJECT_ID) DestroyObject(g_PlObj[i]);
				g_PlUsed[i] = 0; g_PlObj[i] = INVALID_OBJECT_ID; g_PlStart[i] = 0;
				format(q, sizeof q, "DELETE FROM plant_spots WHERE id = %d", id);
				db_free_result(db_query(g_PlantDB, q));
				return SendClientMessage(playerid, PLANT_COL, "Plantation supprimee."), 1;
			}
			return SendClientMessage(playerid, PLANT_COL_ERR, "Plantation introuvable (/plantation liste)."), 1;
		}
		SendClientMessage(playerid, PLANT_COL, "/plantation creer | liste | suppr <id>");
		return 1;
	}
	if (!strcmp(cmdtext, "/planter", true) || !strcmp(cmdtext, "/recolter", true))
	{
		if (!Plant_Do(playerid)) SendClientMessage(playerid, PLANT_COL_ERR, "Aucune plantation ici.");
		return 1;
	}
	return 0;
}
