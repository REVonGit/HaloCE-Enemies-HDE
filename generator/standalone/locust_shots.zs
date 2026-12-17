// the Major's guns' rounds. Its machine gun's: the plasma rifle bolt in red, half as big again (Standalone: the
// library's bolt, hces_lib.zsc, in its colours)
class HCE_LocustPlasma : HCES_PlasmaRifleBolt
{
	Default
	{
		HCES_Projectile.BaseDamage 13;
		HCES_PlasmaBolt.PlasmaColor "ff3018"; HCES_PlasmaBolt.CoreColors "e01408", "FFE8D8";
		HCES_PlasmaBolt.Head "ff3018"; HCES_PlasmaBolt.Core "ffe8d8", 0.42;
		HCES_PlasmaBolt.Smoke "fa4d3c", 0.85; HCES_PlasmaBolt.Burn "ff0000", "ff5020";
		Scale 0.95;
	}
}
// and its side guns': the Spiker's spike, twice the size and a little harder
class HCE_LocustShrapnel : HCES_SpikerSpike
{
	Default
	{
		HCES_SlowProjectile.BaseDamage 14;
		Scale 1.0;
	}
}
