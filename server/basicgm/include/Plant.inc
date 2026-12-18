// [v23ao] Plantations d'herbe : le staff cree des parcelles (/plantation creer),
// les joueurs plantent (/planter), 5 min plus tard recoltent (/recolter) -> "herbe" dans l'inventaire.
#define PLANT_MAX        40
#define PLANT_GROW_SEC   300
#define PLANT_ZONE       6.0      // rayon de la parcelle
#define PLANT_PER_SPOT   8        // plants maximum par parcelle
#define PLANT_MAXP       160
#define PLANT_GAP        1.2      // distance mini entre deux plants
#define PLANT_COL        0x7FD36BFF
#define PLANT_COL_ERR    0xFF5A63FF

new DB:g_PlantDB;
new g_PlUsed[PLANT_MAX], g_PlId[PLANT_MAX];
new Float:g_PlPos[PLANT_MAX][3];
new g_PlBusy[MAX_PLAYERS];
// plants (en memoire) : plusieurs par parcelle
new g_PpUsed[PLANT_MAXP], g_PpSpot[PLANT_MAXP], g_PpStart[PLANT_MAXP], g_PpObj[PLANT_MAXP], g_PpObj2[PLANT_MAXP];
new Float:g_PpPos[PLANT_MAXP][3];

// [v23as] teleportation sure : on fige le joueur jusqu'a ce que le sol du mapping soit charge (sinon on tombe dans le sol)
stock Plant_Tp(playerid, Float:x, Float:y, Float:z)
{
	SetPlayerInterior(playerid, 0); SetPlayerVirtualWorld(playerid, 0);
	TogglePlayerControllable(playerid, 0);
	SetPlayerPos(playerid, x, y, z + 3.0);
	Pts_WaitStream(playerid, x, y, z + 0.5);
	return 1;
}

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
		g_PlUsed[n] = 1;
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
		if (GetPlayerDistanceFromPoint(playerid, g_PlPos[i][0], g_PlPos[i][1], g_PlPos[i][2]) <= PLANT_ZONE) return i;
	}
	return -1;
}

// plant (pret ou non) a moins de r metres du joueur : -1 si aucun
stock Plant_Nearest(playerid, Float:r, bool:readyOnly)
{
	new best = -1, Float:bd = r;
	for (new p = 0; p < PLANT_MAXP; p++)
	{
		if (!g_PpUsed[p] || !g_PpStart[p]) continue;
		if (readyOnly && gettime() - g_PpStart[p] < PLANT_GROW_SEC) continue;
		new Float:d = GetPlayerDistanceFromPoint(playerid, g_PpPos[p][0], g_PpPos[p][1], g_PpPos[p][2]);
		if (d < bd) { bd = d; best = p; }
	}
	return best;
}

stock Plant_Count(spot)
{
	new c = 0;
	for (new p = 0; p < PLANT_MAXP; p++) if (g_PpUsed[p] && g_PpSpot[p] == spot) c++;
	return c;
}

// [v23ao] bouton d'interaction a l'ecran : 230 Planter / 232 Recolter (plus de bouton "ca pousse")
stock Plant_InteractKey(playerid)
{
	if (g_PlBusy[playerid] || GetPlayerVirtualWorld(playerid) != 0 || GetPlayerState(playerid) != PLAYER_STATE_ONFOOT) return 0;
	new s = Plant_Near(playerid);
	if (s == -1) return 0;
	if (Plant_Nearest(playerid, 2.0, true) != -1) return 232;
	if (Plant_Nearest(playerid, PLANT_GAP, false) != -1) return 0;     // trop pres d'un autre plant
	if (Plant_Count(s) >= PLANT_PER_SPOT) return 0;
	return 230;
}

stock Plant_Do(playerid)
{
	new s = Plant_Near(playerid);
	if (s == -1 || g_PlBusy[playerid]) return 0;
	new h = Plant_Nearest(playerid, 2.0, true);
	if (h != -1)
	{
		g_PlBusy[playerid] = 1;
		TogglePlayerControllable(playerid, 0);
		ApplyAnimation(playerid, "BOMBER", "BOM_Plant", 4.1, 0, 0, 0, 0, 0, 1);   // accroupi, plante, se releve
		SetTimerEx("Plant_Harvested", 4000, false, "ii", playerid, h);
		return 1;
	}
	if (Plant_Nearest(playerid, PLANT_GAP, false) != -1) { SendClientMessage(playerid, PLANT_COL_ERR, "Trop pres d'un autre plant : decale-toi."); return 1; }
	if (Plant_Count(s) >= PLANT_PER_SPOT) { SendClientMessage(playerid, PLANT_COL_ERR, "Cette parcelle est pleine."); return 1; }
	new p = -1;
	for (new i = 0; i < PLANT_MAXP; i++) if (!g_PpUsed[i]) { p = i; break; }
	if (p == -1) { SendClientMessage(playerid, PLANT_COL_ERR, "Trop de plantations sur le serveur."); return 1; }
	new Float:x, Float:y, Float:z;
	GetPlayerPos(playerid, x, y, z);
	g_PpUsed[p] = 1; g_PpSpot[p] = s; g_PpStart[p] = 0; g_PpObj[p] = INVALID_OBJECT_ID; g_PpObj2[p] = INVALID_OBJECT_ID;
	g_PpPos[p][0] = x; g_PpPos[p][1] = y; g_PpPos[p][2] = z - 1.0;
	g_PlBusy[playerid] = 1;
	TogglePlayerControllable(playerid, 0);
	ApplyAnimation(playerid, "BOMBER", "BOM_Plant", 4.1, 0, 0, 0, 0, 0, 1);   // accroupi, plante, se releve
	SetTimerEx("Plant_Planted", 4000, false, "ii", playerid, p);
	return 1;
}

forward Plant_Planted(playerid, p);
public Plant_Planted(playerid, p)
{
	if (playerid >= 0 && playerid < MAX_PLAYERS) g_PlBusy[playerid] = 0;
	if (p < 0 || p >= PLANT_MAXP || !g_PpUsed[p]) return 0;
	if (IsPlayerConnected(playerid)) { TogglePlayerControllable(playerid, 1); ClearAnimations(playerid); }
	g_PpStart[p] = gettime();
	g_PpObj[p] = CreateObject(806, g_PpPos[p][0], g_PpPos[p][1], g_PpPos[p][2] - 0.9, 0.0, 0.0, 0.0, 150.0);
	MoveObject(g_PpObj[p], g_PpPos[p][0], g_PpPos[p][1], g_PpPos[p][2] - 0.2, 0.7 / float(PLANT_GROW_SEC));
	if (IsPlayerConnected(playerid)) SendClientMessage(playerid, PLANT_COL, "Plantation : graine plantee. Reviens dans 5 minutes pour recolter.");
	return 1;
}

forward Plant_Harvested(playerid, p);
public Plant_Harvested(playerid, p)
{
	if (playerid >= 0 && playerid < MAX_PLAYERS) g_PlBusy[playerid] = 0;
	if (IsPlayerConnected(playerid)) { TogglePlayerControllable(playerid, 1); ClearAnimations(playerid); }
	if (p < 0 || p >= PLANT_MAXP || !g_PpUsed[p] || !g_PpStart[p]) return 0;
	if (g_PpObj[p] != INVALID_OBJECT_ID) DestroyObject(g_PpObj[p]);
	if (g_PpObj2[p] != INVALID_OBJECT_ID) DestroyObject(g_PpObj2[p]);
	g_PpUsed[p] = 0; g_PpStart[p] = 0;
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
		Plant_Tp(playerid, 1172.03, -1323.09, 14.4562);
		SendClientMessage(playerid, PLANT_COL, "Tu es a l'hopital All Saints.");
		return 1;
	}
	if (!strcmp(cmdtext, "/tparmee", true))
	{
		if (Admin_Level(playerid) < 1) return 0;
		Plant_Tp(playerid, 2720.4, -2369.6, 13.2);
		SendClientMessage(playerid, PLANT_COL, "Tu es a la base de l'armee de Los Santos.");
		return 1;
	}
	if (!strcmp(cmdtext, "/plantation", true, 11))
	{
		if (Admin_Level(playerid) < 4) return 0;
		new sub[64];
		sub[0] = 0;
		if (cmdtext[11] == ' ') strcat(sub, cmdtext[12], sizeof sub);
		if (!strcmp(sub, "creer", true, 5))
		{
			new n = -1;
			for (new i = 0; i < PLANT_MAX; i++) if (!g_PlUsed[i]) { n = i; break; }
			if (n == -1) return SendClientMessage(playerid, PLANT_COL_ERR, "Plantations : maximum atteint."), 1;
			new Float:x, Float:y, Float:z, q[120], DBResult:r, f[12];
			GetPlayerPos(playerid, x, y, z);
			if (sub[5] == ' ')      // /plantation creer <x> <y> <z>
			{
				new c1 = strfind(sub, " ", false, 6);
				x = floatstr(sub[6]);
				y = (c1 != -1) ? floatstr(sub[c1 + 1]) : y;
				new c2 = (c1 != -1) ? strfind(sub, " ", false, c1 + 1) : -1;
				z = (c2 != -1) ? floatstr(sub[c2 + 1]) : z;
			}
			format(q, sizeof q, "INSERT INTO plant_spots (x, y, z) VALUES (%.3f, %.3f, %.3f)", x, y, z);
			db_free_result(db_query(g_PlantDB, q));
			r = db_query(g_PlantDB, "SELECT last_insert_rowid()");
			db_get_field(r, 0, f, sizeof f); db_free_result(r);
			g_PlId[n] = strval(f); g_PlPos[n][0] = x; g_PlPos[n][1] = y; g_PlPos[n][2] = z;
			g_PlUsed[n] = 1;
			format(q, sizeof q, "Plantation #%d creee ici. Les joueurs auront le bouton Planter en arrivant dessus.", g_PlId[n]);
			return SendClientMessage(playerid, PLANT_COL, q), 1;
		}
		if (!strcmp(sub, "liste", true))
		{
			new c = 0, q[100];
			for (new i = 0; i < PLANT_MAX; i++)
			{
				if (!g_PlUsed[i]) continue;
				format(q, sizeof q, "Plantation #%d : %.0f, %.0f, %.0f%s", g_PlId[i], g_PlPos[i][0], g_PlPos[i][1], g_PlPos[i][2], "");
				SendClientMessage(playerid, PLANT_COL, q); c++;
			}
			if (!c) SendClientMessage(playerid, PLANT_COL, "Aucune plantation. /plantation creer");
			return 1;
		}
		if (!strcmp(sub, "aller", true, 5))
		{
			new id = strval(sub[5]);
			for (new i = 0; i < PLANT_MAX; i++)
			{
				if (!g_PlUsed[i] || g_PlId[i] != id) continue;
				Plant_Tp(playerid, g_PlPos[i][0], g_PlPos[i][1], g_PlPos[i][2] + 0.5);
				return SendClientMessage(playerid, PLANT_COL, "Tu es sur la plantation."), 1;
			}
			return SendClientMessage(playerid, PLANT_COL_ERR, "Plantation introuvable (/plantation liste)."), 1;
		}
		if (!strcmp(sub, "suppr", true, 5))
		{
			new id = strval(sub[5]), q[80];
			for (new i = 0; i < PLANT_MAX; i++)
			{
				if (!g_PlUsed[i] || g_PlId[i] != id) continue;
				for (new p = 0; p < PLANT_MAXP; p++)
				{
					if (!g_PpUsed[p] || g_PpSpot[p] != i) continue;
					if (g_PpObj[p] != INVALID_OBJECT_ID) DestroyObject(g_PpObj[p]);
					if (g_PpObj2[p] != INVALID_OBJECT_ID) DestroyObject(g_PpObj2[p]);
					g_PpUsed[p] = 0;
				}
				g_PlUsed[i] = 0;
				format(q, sizeof q, "DELETE FROM plant_spots WHERE id = %d", id);
				db_free_result(db_query(g_PlantDB, q));
				return SendClientMessage(playerid, PLANT_COL, "Plantation supprimee."), 1;
			}
			return SendClientMessage(playerid, PLANT_COL_ERR, "Plantation introuvable (/plantation liste)."), 1;
		}
		SendClientMessage(playerid, PLANT_COL, "/plantation creer [x y z] | liste | suppr <id> | aller <id>");
		return 1;
	}
	if (!strcmp(cmdtext, "/planter", true) || !strcmp(cmdtext, "/recolter", true))
	{
		if (!Plant_Do(playerid)) SendClientMessage(playerid, PLANT_COL_ERR, "Aucune plantation ici.");
		return 1;
	}
	return 0;
}

// [v23ar] clic sur la carte = teleportation (staff) ; icones de la carte pour les points de location / parking
forward Plant_ClickMap(playerid, Float:x, Float:y, Float:z);
public Plant_ClickMap(playerid, Float:x, Float:y, Float:z)
{
	if (Admin_Level(playerid) < 1) return 0;
	if (IsPlayerInAnyVehicle(playerid) && GetPlayerVehicleSeat(playerid) == 0)
	{
		new v = GetPlayerVehicleID(playerid);
		SetVehiclePos(v, x, y, z + 1.0);
	}
	else
	{
		new Float:fz = z;
		SetPlayerPosFindZ(playerid, x, y, 1000.0);
		GetPlayerPos(playerid, x, y, fz);
		Plant_Tp(playerid, x, y, fz);
	}
	SendClientMessage(playerid, PLANT_COL, "Teleporte sur ton marqueur de carte.");
	return 1;
}

stock Plant_AppendBlips(json[], size, &n)
{
	new part[64];
	for (new i = 0; i < g_SvcRentCount; i++)
	{
		n++;
		format(part, sizeof part, "%s{\"x\":%.1f,\"y\":%.1f,\"icon\":84}", (n > 1) ? (",") : (""), g_SvcRentPts[i][0], g_SvcRentPts[i][1]);
		strcat(json, part, size);
	}
	return 1;
}
