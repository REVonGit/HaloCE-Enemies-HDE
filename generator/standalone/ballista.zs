// Ballista bolts fly straight. A single bolt arms on impact, independently
// of the ordinary Needler's seven-hit counter. Use the standalone damage
// multiplier, shield interaction, particles and friendly-fire rules.
class HCE_BallistaNeedle : HCES_Needle
{
	Default
	{
		Radius 9; Height 6; Speed 45.6; Scale 1.25;
		BounceType "None";
		-BOUNCEONWALLS -BOUNCEONFLOORS -BOUNCEONCEILINGS
		HCES_SlowProjectile.BaseDamage 25;
	}
	override void BeginPlay() { Super.BeginPlay(); shatterdmg *= 5; }
	override void Handle_Homing(double turnMax, bool ignoreCorpses) {}
	virtual Name SplinterClass() { return 'HCE_Needle'; }

	override int SpecialMissileHit(Actor victim)
	{
		if(!bMISSILE || !victim || victim == target || !victim.bSHOOTABLE || victim.health <= 0 || HCES_SameSide(victim)) return 1;
		bMISSILE = false; bNOGRAVITY = true; vel = (0, 0, 0);
		hitactor = victim;
		hitoffs = level.Vec3Diff(victim.pos, pos);
		hitangle = victim.angle;
		SetStateLabel("Impaled");
		victim.DamageMobj(self, target, int(truedamage), 'Needle', 0, angle);
		return 1;
	}

	override int DoSpecialDamage(Actor victim, int damage, Name damageType)
	{
		// Preserve the blast's distance falloff and the reduced self damage.
		if(damageType == 'Explosive') return damage;
		return Super.DoSpecialDamage(victim, damage, damageType);
	}

	override void Tick()
	{
		Super.Tick();
		if(bDestroyed || !hitactor || isFrozen()) return;
		Vector2 r = RotateVector(hitoffs.xy, hitactor.angle - hitangle);
		SetOrigin(hitactor.pos + (r, hitoffs.z), true);
	}

	void BurstNeedles()
	{
		let struck = hitactor;
		let flare = Spawn("HCES_NeedleBurst", pos);
		if(flare) flare.A_SetScale(1.5);
		A_StartSound("HCES/Halo/Weapons/Needler/SuperCombine", CHAN_AUTO, CHANF_OVERLAP);
		A_QuakeEx(4, 6, 4, 35, 0, 1028, "", QF_SCALEUP | QF_SCALEDOWN);
		if(struck && struck.health > 0 && shatterdmg >= 1)
			struck.DamageMobj(self, target, int(shatterdmg), 'Explosive', 0, angle);
		HCES_Math.Blast(self, target, int(128 * DamageMultiply), 200, 'Explosive');
		Name kind = SplinterClass();
		for(int i = 0; i < 45; i++)
		{
			let part = HCE_Needle(Spawn(kind, pos, NO_REPLACE));
			if(!part) continue;
			part.target = target;
			part.burstVictim = struck;
			part.angle = frandom[HCESBallista](0, 360);
			part.pitch = frandom[HCESBallista](-90, 90);
			part.vel = HCES_Math.VecFromAngles(part.angle, part.pitch, part.Speed);
			HCES_EnemyBase.HCE_ScaleProjectile(part, DamageMultiply);
		}
	}

	States
	{
	Death:
	XDeath:
	Crash:
		HCEM A 35 Bright { bMISSILE = false; vel = (0, 0, 0); }
		Goto Burst;
	Impaled:
		HCEM A 8 Bright;
	Burst:
		TNT1 A 0 { BurstNeedles(); }
		Stop;
	}
}

class HCE_Needle : HCES_Needle
{
	// A shard clears the struck body before it can stick to it again.
	// No per-shard inventory thinker is needed for the grace period.
	Actor burstVictim;
	override int SpecialMissileHit(Actor victim)
	{
		if(burstVictim && victim == burstVictim && GetAge() <= 16) return 1;
		return Super.SpecialMissileHit(victim);
	}
}
