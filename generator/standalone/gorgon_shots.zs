// The Gorgon's burst uses the same launch and fuse as the Ballista.
// Its splinters keep their initial headings even when a target is nearby.
class HCE_GorgonBallista : HCE_BallistaNeedle
{
	override Name SplinterClass() { return 'HCE_GorgonSplinter'; }
}
class HCE_GorgonSplinter : HCE_Needle
{
	override void Handle_Homing(double turnMax, bool ignoreCorpses) {}
}
