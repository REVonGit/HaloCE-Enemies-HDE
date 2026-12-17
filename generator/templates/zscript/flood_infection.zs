	// Infection forms hunt bodies and raise them as Flood: a dead Marine, Elite or Grunt comes back as the combat form
	// of its kind (HCE_HostForm), holding the gun it dropped if that still lies by the body; a fallen Flood combat form
	// is reanimated as it was (HCE_Revive). Out of a fight any body within 512 units; in one, only a body nearer than
	// the target and within 384. One infection form to a body (hce_feedBy).
	// Claims expire on lost progress. A nearby crawler can then try a different route.
	Actor hce_skipBody;
	int hce_skipUntil, hce_progressUntil, hce_approachUntil;
	double hce_bestGap;

	void HCE_ReleaseMeal(bool skip)
	{
		let c = HaloDoom_EnemyBase(hce_feedTarget);
		if(c && c.hce_feedBy == self) c.hce_feedBy = null;
		if(skip) { hce_skipBody = c; hce_skipUntil = level.maptime + 5*TICRATE; }
		hce_feedTarget = null;
		if(hce_action == HCE_ACT_FEED) hce_action = HCE_ACT_IDLE;
		hce_actionTics = 0;
	}

	bool HCE_MealVisible(HaloDoom_EnemyBase c, bool touching)
	{
		double dz = abs(c.pos.z-pos.z);
		if(dz > (touching ? max(8.,MaxStepHeight) : max(32.,MaxStepHeight*2))) return false;
		return CheckSight(c, SF_IGNOREVISIBILITY);
	}

	override bool HCE_SeekCorpse()
	{
		if(hce_feedTarget) HCE_ReleaseMeal(false);
		if(hce_latchHost || hce_crawl || ++hce_actionTics < 20) return false;
		if(level.maptime >= hce_skipUntil) hce_skipBody = null;
		hce_actionTics = 0;
		let it = BlockThingsIterator.Create(self, 512);
		Actor best = null; double bd = 513;
		while(it.Next())
		{
			let c = HaloDoom_EnemyBase(it.thing);
			if(!c || c == hce_skipBody || !c.bCORPSE || c.health > 0 || !c.hce_enabled || c.hce_gibbed || c.hce_derezSlot > 0) continue;
			if(c.hce_feedBy && c.hce_feedBy != self && c.hce_feedBy.health > 0) continue;
			if(!HCE_CanInfect(c)) continue;
			double d = Distance2D(c);
			if(d <= 512 && d < bd && HCE_MealVisible(c, false)) { bd = d; best = c; }
		}
		if(!best) return false;
		if(target && target.health > 0 && (bd > 384 || bd > Distance2D(target))) return false;   // the fight comes first
		hce_feedTarget = best;
		hce_bestGap = bd;
		hce_progressUntil = level.maptime + 2*TICRATE;
		hce_approachUntil = level.maptime + 8*TICRATE;
		HaloDoom_EnemyBase(best).hce_feedBy = self;
		hce_action = HCE_ACT_FEED;
		return true;
	}
	// a body this infection form can take: a fallen Flood combat form that rises again, or a Marine, Elite, Grunt or
	// Brute or Dr'aeth with a Flood form of its own, or an Engineer (it becomes Halo Wars' Bomber form) (the Brutes only with the Digsite add-on's Flood Brute loaded)
	bool HCE_CanInfect(HaloDoom_EnemyBase c)
	{
		if(c.hce_team == HCE_TEAM_FLOOD) return c.bHCE_Resurrects && c.hce_reviveTics <= 0 && !c.hce_deadForGood;
		if(c.bHCE_Resurrects) return false;
		String cn = c.GetClassName();
		if(cn.IndexOf("Draeth") >= 0) return c.hce_team == HCE_TEAM_COVENANT;
		if(cn.IndexOf("Engineer") >= 0)                       // an Engineer: Halo Wars' Bomber form (hce_flood_hw.zsc)
		{
			String fbm = "HCE_FloodBomber";
			class<Actor> kb = fbm;
			return c.hce_team == HCE_TEAM_COVENANT && kb != null;
		}
		if(cn.IndexOf("Brute") >= 0)
		{
			String fb = "HCE_FloodcombatBruteMinorUnarmed";      // (looked up at run time: the add-on may not be loaded)
			class<Actor> k = fb;
			return c.hce_team == HCE_TEAM_COVENANT && k != null;
		}
		if(c.hce_team == HCE_TEAM_HUMAN) return c.hce_type == 7;
		if(c.hce_team == HCE_TEAM_COVENANT) return (c.hce_type == 0 && cn.IndexOf("Elite") >= 0) || (c.hce_type == 2 && cn.IndexOf("Grunt") >= 0);
		return false;
	}
	// The combat form a host becomes: its kind's Flood form carrying the host's gun if one does (and gun is set to the
	// dropped pickup by the body, taken with it), else its kind's unarmed form. To change who becomes what, edit the
	// lists: first match on the gun wins, the last entry is the unarmed fallback
	Name HCE_HostForm(HaloDoom_EnemyBase c, out Actor gun, bool live = false)
	{
		String ODST = "HCE_FloodcombatOdstAssaultRifle HCE_FloodcombatOdstShotgun HCE_FloodcombatOdstSniperRifle HCE_FloodcombatHumanArmoredPistol HCE_FloodcombatHumanArmoredRocketLauncher HCE_FloodcombatHumanArmoredUnarmed";
		String ARMORED = "HCE_FloodcombatHumanArmoredAssaultRifle HCE_FloodcombatHumanArmoredPistol HCE_FloodcombatHumanArmoredRocketLauncher HCE_FloodcombatHumanArmoredShotgun HCE_FloodcombatHumanArmoredSniperRifle HCE_FloodcombatHumanArmoredUnarmed";
		String MARINE = "HCE_FloodcombatHumanUnarmoredAssaultRifle HCE_FloodcombatHumanUnarmoredPistol HCE_FloodcombatHumanFlameThrower HCE_FloodcombatHumanNeedler HCE_FloodcombatHumanPlasmaPistol HCE_FloodcombatHumanPlasmaRifle HCE_FloodcombatHumanRocketLauncher HCE_FloodcombatHumanShotgun HCE_FloodcombatHumanUnarmoredUnarmed";
		String MINOR = "HCE_FloodcombatEliteMinorNeedler HCE_FloodcombatEliteMinorPlasmaPistol HCE_FloodcombatEliteMinorPlasmaRifle HCE_FloodcombatEliteMinorUnarmed";
		String MAJOR = "HCE_FloodcombatEliteMajorNeedler HCE_FloodcombatEliteMajorPlasmaPistol HCE_FloodcombatEliteMajorPlasmaRifle HCE_FloodcombatEliteMajorUnarmed";
		// the Flood Brutes by the Brute's rank (the Majors take the Stalkers and the jump-pack Brutes, the Captains the Chieftain)
		String BMINOR = "HCE_FloodcombatBruteMinorAssaultRifle HCE_FloodcombatBruteMinorPlasmaRifle HCE_FloodcombatBruteHonorGuardSpiker HCE_FloodcombatBruteMajorShotgun HCE_FloodcombatBruteMinorUnarmed";
		String BMAJOR = "HCE_FloodcombatBruteMajorSpiker HCE_FloodcombatBruteMajorShotgun HCE_FloodcombatBruteMinorAssaultRifle HCE_FloodcombatBruteMinorPlasmaRifle HCE_FloodcombatBruteMajorUnarmed";
		String BCAPTAIN = "HCE_FloodcombatBruteCaptainPlasmaRifle HCE_FloodcombatBruteCaptainShotgun HCE_FloodcombatBruteMinorAssaultRifle HCE_FloodcombatBruteMajorSpiker HCE_FloodcombatBruteCaptainUnarmed";
		String BHONOR = "HCE_FloodcombatBruteHonorGuardAssaultRifle HCE_FloodcombatBruteHonorGuardSpiker HCE_FloodcombatBruteCaptainPlasmaRifle HCE_FloodcombatBruteMajorShotgun HCE_FloodcombatBruteHonorGuardUnarmed";
		String ELITE = "HCE_FloodcombatEliteCommanderEnergySword HCE_FloodcombatEliteUltraFuelRod HCE_FloodcombatEliteAssaultRifle HCE_FloodcombatEliteFlameThrower HCE_FloodcombatEliteNeedler HCE_FloodcombatElitePistol HCE_FloodcombatElitePlasmaPistol HCE_FloodcombatElitePlasmaRifle HCE_FloodcombatEliteRocketLauncher HCE_FloodcombatEliteShotgun HCE_FloodcombatEliteSniperRifle HCE_FloodcombatEliteUnarmed";
		// a Grunt: the armed Flood Grunt carrying its gun, else the bursting one
		String GRUNT = "HCE_FloodGruntPlasmaPistol HCE_FloodGruntNeedler HCE_FloodGrunt";
		// a Dr'aeth: the Flood Dr'aeth (generator/post/flood_draeth.py)
		String DRAETH = "HCE_FloodcombatDraethNeedler HCE_FloodcombatDraethPlasmaRifle HCE_FloodcombatDraethUnarmed";
		gun = null;
		String cn = c.GetClassName();
		if(c.hce_type == 0 && cn.IndexOf("Stealth") >= 0) return 'HCE_FloodcombatEliteStealthUnarmed';
		// the host's dropped gun, if it still lies by the body
		Name w = c.hce_dropWeapon;
		if(w != 'None' && w != '')
		{
			let it = BlockThingsIterator.Create(c, 64);       // a plain Weapon, or HaloDoom Evolved's pickup proxy for one
			while(it.Next())
				if(it.thing != c && c.Distance2D(it.thing) < 64 && HCE_GroundWeaponClass(it.thing) == w) { gun = it.thing; break; }
		}
		Name wn = gun || live ? w : 'None';           // (a living host still has its gun in hand)
		if(cn.IndexOf("Engineer") >= 0) return 'HCE_FloodBomber';
		if(cn.IndexOf("Draeth") >= 0) return HCE_PickForm(DRAETH, wn);
		if(c.hce_type == 2) return HCE_PickForm(GRUNT, wn);
		if(cn.IndexOf("Brute") >= 0)
			return HCE_PickForm(cn.IndexOf("HonorGuard") >= 0 ? BHONOR : cn.IndexOf("Captain") >= 0 || cn.IndexOf("Chieftain") >= 0 ? BCAPTAIN
				: cn.IndexOf("Minor") >= 0 ? BMINOR : BMAJOR, wn);
		if(c.hce_type == 7) return cn.IndexOf("Odst") >= 0 ? HCE_PickForm(ODST, wn) : cn.IndexOf("Armored") >= 0 ? HCE_PickForm(ARMORED, wn) : HCE_PickForm(MARINE, wn);
		return cn.IndexOf("Minor") >= 0 ? HCE_PickForm(MINOR, wn) : cn.IndexOf("Major") >= 0 ? HCE_PickForm(MAJOR, wn) : HCE_PickForm(ELITE, wn);
	}
	// the first of the forms (space-separated class names) carrying gun w (its default hce_dropWeapon), else the last (the unarmed one)
	static Name HCE_PickForm(String list, Name w)
	{
		Array<String> forms; list.Split(forms, " ");
		for(int i = 0; i < forms.Size() - 1; i++)
		{
			class<Actor> k = forms[i];
			let d = k ? HaloDoom_EnemyBase(GetDefaultByType(k)) : null;
			if(d && w != 'None' && d.hce_dropWeapon == w) return forms[i];
		}
		return forms[forms.Size() - 1];
	}
	// The feed action set up by HCE_SeekCorpse: walks to the chosen body and plays the feed animation for 3 s. Then a
	// fallen Flood form gets up again; anyone else is replaced by its combat form (HCE_HostForm), which takes the
	// host's gun from the floor if it carries it, plays its rise animation and goes to See. The infection form is
	// spent. Aborts to idle if the body is gone or no longer a corpse.
	override void HCE_Feed()
	{
		let c = HaloDoom_EnemyBase(hce_feedTarget);
		if(!c || c.hce_feedBy != self || !c.bCORPSE || c.health > 0 || c.hce_gibbed || c.hce_derezSlot > 0)
		{ HCE_ReleaseMeal(false); return; }
		double gap = Distance2D(c);
		if(gap > radius + c.radius + 4)
		{
			if(gap < hce_bestGap - 6) { hce_bestGap = gap; hce_progressUntil = level.maptime + 2*TICRATE; }
			if(level.maptime >= min(hce_progressUntil, hce_approachUntil)
				|| (level.maptime % 12 == 0 && !HCE_MealVisible(c, false))) { HCE_ReleaseMeal(true); return; }
			double dir = AngleTo(c);
			HCE_Move(HCE_PickHeading(dir,dir), hce_runSpeed);
			A_SetAngle(AngleTo(c), SPF_INTERPOLATE);
			HCE_Play(HCE_A_MOVE_F);
			return;
		}
		if(hce_curAnimKind != HCE_A_FEED || hce_reviveTics <= 1)
		{
			if(!HCE_MealVisible(c, true) || !HCE_CanInfect(c)) { HCE_ReleaseMeal(true); return; }
		}
		if(hce_curAnimKind != HCE_A_FEED) { HCE_Play(HCE_A_FEED, true, true); hce_leapState = 0; hce_reviveTics = 35 * 3; return; }
		if(--hce_reviveTics > 0) return;
		c.hce_feedBy = null;
		if(c.hce_team == HCE_TEAM_FLOOD)
		{
			// it gets up holding its gun again: the one it dropped is taken back off the floor (and drops again when it dies)
			Name w = c.hce_dropWeapon;
			let it = BlockThingsIterator.Create(c, 64);
			while(w != 'None' && it.Next())
				if(it.thing != c && c.Distance2D(it.thing) < 64 && HCE_GroundWeaponClass(it.thing) == w) { it.thing.Destroy(); c.hce_gunDropped = false; break; }
			c.HCE_Revive();
			Destroy();
			return;
		}
		Actor gun;
		Name nc = HCE_HostForm(c, gun);
		class<Actor> cc = nc;
		if(cc)
		{
			let f = Spawn(cc, c.pos, ALLOW_REPLACE);
			if(f)
			{
				f.angle = c.angle;
				let fe = HaloDoom_EnemyBase(f);
				if(fe && gun && fe.hce_dropWeapon == c.hce_dropWeapon) gun.Destroy();     // it took the gun up
				else if(fe && gun && fe.HCE_LoadoutIndex(c.hce_dropWeapon) >= 0) { fe.HCE_EquipGun(c.hce_dropWeapon); gun.Destroy(); }   // (no form of its own with it: in its hand all the same)
				if(fe && fe.HCE_HasAnim(HCE_A_RESURRECT_F)) fe.HCE_PlayLocked(HCE_A_RESURRECT_F);
				f.SetStateLabel("See");
			}
			if(f) { c.Destroy(); Destroy(); return; }
		}
		// A missing optional variant should leave both actors intact.
		HCE_ReleaseMeal(true);
	}
	override Sound HCE_PopSound() { return "HCE/FloodInfection/Pop"; }
