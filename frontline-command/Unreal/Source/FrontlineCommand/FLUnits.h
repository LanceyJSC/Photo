#pragma once
#include "CoreMinimal.h"
#include "Rules/FLRules.h"
#include "FLRig.h"

/** How a unit fights: which model rises from its card, what it sounds like and how its weapon leaves it. New cards that need
 *  something other than the default for their type get one line in the table below. */
enum class EFLMove : uint8 { Ground, Hover, Pass, Foot };
enum class EFLRound : uint8 { Shell, Bullet, Missile, Bomb };
/** How a missile leaves: off a rail with its motor burning; dropped, then lit once clear of the aircraft; out of a tube; thrown up out of a standing tube, then lit; or the aircraft itself dives in. */
enum class EFLLaunch : uint8 { Rail, Drop, Tube, Cold, Dive };
/** Size stretches the camera distances to suit the model; Speed is how fast it flies past. Weapon is the model of the missile where the rig has none hanging under the wings.
 *  bArc: fires high over the horizon, so what it fires comes down steeply. */
struct FFLFighter
{
	const TCHAR* Model; const TCHAR* Fire; const TCHAR* Engine; EFLMove Move; int32 Shots; float Gap; float Flash;
	EFLRound Round = EFLRound::Shell; float Size = 1.f, Speed = 1.f, Scale = .25f; const TCHAR* Weapon = TEXT(""); EFLLaunch Launch = EFLLaunch::Tube; bool bArc = false;
};
inline const TCHAR* NationCode(FL::ENation N) { static const TCHAR* C[] = {TEXT("us"), TEXT("uk"), TEXT("ru"), TEXT("cn")}; return C[(int32)N]; }

namespace FLKinds   // the usual kinds of unit, so that a card's line only says what is special about it
{
inline FFLFighter Tank(const TCHAR* Model, const TCHAR* Engine = TEXT("engine_leopard2"), float Size = 1.f) { return {Model, TEXT("gun_abrams"), Engine, EFLMove::Ground, 1, 0.f, 1.f, EFLRound::Shell, Size}; }
inline FFLFighter Autocannon(const TCHAR* Model, const TCHAR* Engine = TEXT("engine_leopard2")) { return {Model, TEXT("gun_bradley"), Engine, EFLMove::Ground, 5, .16f, .45f, EFLRound::Bullet, .92f}; }
inline FFLFighter Howitzer(const TCHAR* Model, const TCHAR* Engine = TEXT("engine_leopard2")) { return {Model, TEXT("gun_howitzer"), Engine, EFLMove::Ground, 1, 0.f, 1.25f, EFLRound::Shell, 1.15f, 1.f, .25f, TEXT(""), EFLLaunch::Tube, true}; }
inline FFLFighter Rockets(const TCHAR* Model, const TCHAR* Weapon, int32 Shots, float Gap, float Size = 1.15f) { return {Model, TEXT("rpg_fire"), TEXT("engine_tank_loop"), EFLMove::Ground, Shots, Gap, 1.f, EFLRound::Missile, Size, 1.f, .25f, Weapon, EFLLaunch::Tube, true}; }
inline FFLFighter Jet(const TCHAR* Model, const TCHAR* Engine, const TCHAR* Weapon = TEXT("")) { return {Model, TEXT("rpg_fire"), Engine, EFLMove::Pass, 1, 0.f, .5f, EFLRound::Missile, 1.35f, 1.f, .25f, Weapon, EFLLaunch::Drop}; }
inline FFLFighter Drone(const TCHAR* Model) { return {Model, TEXT("rpg_fire"), TEXT(""), EFLMove::Pass, 1, 0.f, .4f, EFLRound::Missile, 1.2f, .35f, .25f, TEXT(""), EFLLaunch::Rail}; }
inline FFLFighter Gunship(const TCHAR* Model, const TCHAR* Gun) { return {Model, Gun, TEXT("heli_oh58_loop"), EFLMove::Hover, 7, .11f, .4f, EFLRound::Bullet, 1.2f}; }
inline FFLFighter AntiTank(const TCHAR* Model, const TCHAR* Weapon, bool bArc) { return {Model, TEXT("rpg_fire"), TEXT(""), EFLMove::Foot, 1, 0.f, .4f, EFLRound::Missile, 1.f, 1.f, .25f, Weapon, EFLLaunch::Tube, bArc}; }
inline FFLFighter Riflemen(const TCHAR* Model) { return {Model, TEXT("rifle_firefight"), TEXT(""), EFLMove::Foot, 14, .085f, .13f, EFLRound::Bullet}; }
}
inline FFLFighter FighterFor(const FL::FCard& C)
{
	using namespace FLKinds;
	static const TMap<FString, FFLFighter> Special = {
		// United States
		{TEXT("us_abrams"), Tank(TEXT("Abrams"), TEXT("engine_tank_loop"))},
		{TEXT("us_bradley"), Autocannon(TEXT("Bradley"), TEXT("engine_tank_loop"))},
		{TEXT("us_paladin"), Howitzer(TEXT("Paladin"))},
		{TEXT("us_himars"), Rockets(TEXT("Himars"), TEXT("Gmlrs"), 3, .34f)},
		{TEXT("us_javelin"), AntiTank(TEXT("Team_us"), TEXT("JavelinRnd"), true)},
		{TEXT("us_f16"), Jet(TEXT("F16"), TEXT("jet_f16_takeoff"))},
		{TEXT("us_f35"), Jet(TEXT("F35"), TEXT("jet_f35_pass"), TEXT("Aam"))},
		{TEXT("us_reaper"), Drone(TEXT("Reaper"))},
		{TEXT("us_b1b"), {TEXT("B1B"), TEXT(""), TEXT("jet_f15_launch"), EFLMove::Pass, 6, .13f, .2f, EFLRound::Bomb, 1.9f, .7f, .17f, TEXT("Jdam"), EFLLaunch::Drop}},
		// United Kingdom
		{TEXT("uk_chally"), Tank(TEXT("Challenger"))},
		{TEXT("uk_warrior"), Autocannon(TEXT("Warrior"))},
		{TEXT("uk_ajax"), Autocannon(TEXT("Ajax"))},
		{TEXT("uk_as90"), Howitzer(TEXT("AS90"))},
		{TEXT("uk_m270"), Rockets(TEXT("M270"), TEXT("Gmlrs"), 3, .34f)},
		{TEXT("uk_nlaw"), AntiTank(TEXT("Team_uk"), TEXT("NlawRnd"), false)},
		{TEXT("uk_typhoon"), Jet(TEXT("Typhoon"), TEXT("jet_f15_launch"))},
		{TEXT("uk_f35b"), Jet(TEXT("F35B"), TEXT("jet_f35c_pass"), TEXT("Aam"))},
		// Russia
		{TEXT("ru_t90"), Tank(TEXT("T90"))},
		{TEXT("ru_t14"), Tank(TEXT("T14"))},
		{TEXT("ru_bmp3"), Autocannon(TEXT("BMP3"), TEXT("engine_tank_loop"))},
		{TEXT("ru_msta"), Howitzer(TEXT("Msta"))},
		{TEXT("ru_tos"), Rockets(TEXT("Tos"), TEXT("Tos220"), 5, .20f, 1.05f)},
		{TEXT("ru_kornet"), AntiTank(TEXT("Team_ru"), TEXT("KornetRnd"), false)},
		{TEXT("ru_su35"), Jet(TEXT("Su35"), TEXT("jet_f15_launch"))},
		{TEXT("ru_su57"), Jet(TEXT("Su57"), TEXT("jet_f35_pass"), TEXT("R77"))},
		{TEXT("ru_ka52"), Gunship(TEXT("Ka52"), TEXT("gun_bradley"))},
		{TEXT("ru_lancet"), {TEXT("Lancet"), TEXT(""), TEXT(""), EFLMove::Pass, 1, 0.f, .2f, EFLRound::Missile, .42f, .22f, .25f, TEXT("Lancet"), EFLLaunch::Dive, true}},
		// China
		{TEXT("cn_type99"), Tank(TEXT("Type99"))},
		{TEXT("cn_type15"), Tank(TEXT("Type15"))},
		{TEXT("cn_zbd04"), Autocannon(TEXT("ZBD04"), TEXT("engine_tank_loop"))},
		{TEXT("cn_pcl181"), Howitzer(TEXT("PLZ05"))},
		{TEXT("cn_phl16"), Rockets(TEXT("PHL16"), TEXT("PHL370"), 2, .55f, 1.3f)},
		{TEXT("cn_hj12"), AntiTank(TEXT("Team_cn"), TEXT("HJ12Rnd"), true)},
		{TEXT("cn_j10"), Jet(TEXT("J10"), TEXT("jet_f16_takeoff"))},
		{TEXT("cn_j20"), Jet(TEXT("J20"), TEXT("jet_f35_pass"), TEXT("PL15"))},
		{TEXT("cn_z10"), Gunship(TEXT("Z10"), TEXT("gun_bradley"))},
		{TEXT("cn_wingloong"), Drone(TEXT("WingLoong"))},
		{TEXT("cn_h6k"), {TEXT("H6K"), TEXT("rpg_fire"), TEXT("jet_f15_launch"), EFLMove::Pass, 2, .45f, .6f, EFLRound::Missile, 1.9f, .7f, .17f, TEXT(""), EFLLaunch::Drop}},
	};
	if (const FFLFighter* F = Special.Find(UTF8_TO_TCHAR(C.Art))) return *F;
	const int32 N = (int32)C.Nation;   // a new card without a line of its own borrows its nation's usual vehicle
	static const TCHAR* Squads[] = {TEXT("Squad_us"), TEXT("Squad_uk"), TEXT("Squad_ru"), TEXT("Squad_cn")}; static const TCHAR* Tanks[] = {TEXT("Abrams"), TEXT("Challenger"), TEXT("T90"), TEXT("Type99")}; static const TCHAR* Guns[] = {TEXT("Paladin"), TEXT("AS90"), TEXT("Msta"), TEXT("PLZ05")}; static const TCHAR* Jets[] = {TEXT("F16"), TEXT("Typhoon"), TEXT("Su35"), TEXT("J10")}; static const TCHAR* Gunships[] = {TEXT("Apache"), TEXT("ApacheUK"), TEXT("Ka52"), TEXT("Z10")};
	switch (C.Type)
	{
	case FL::EType::Tank: return Tank(Tanks[N]);
	case FL::EType::Artillery: return Howitzer(Guns[N]);
	case FL::EType::Fighter: return Jet(Jets[N], TEXT("jet_f15_launch"));
	case FL::EType::Bomber: return Gunship(Gunships[N], N < 2 ? TEXT("gun_apache") : TEXT("gun_bradley"));
	default: return Riflemen(Squads[N]);
	}
}
/** The air defence battery each nation fires at aircraft that attack it. */
inline FFLFighter BatteryOf(const FString& Nation)
{
	auto B = [](const TCHAR* Model, const TCHAR* Weapon, EFLLaunch L, float Size) { return FFLFighter{Model, TEXT("rpg_fire"), TEXT(""), EFLMove::Ground, 1, 0.f, 1.2f, EFLRound::Missile, Size, 1.f, .25f, Weapon, L, false}; };
	return Nation == TEXT("uk") ? B(TEXT("SkySabre"), TEXT("Camm"), EFLLaunch::Cold, 1.1f) : Nation == TEXT("ru") ? B(TEXT("S400"), TEXT("S400Rnd"), EFLLaunch::Cold, 1.35f) : Nation == TEXT("cn") ? B(TEXT("HQ9"), TEXT("HQ9Rnd"), EFLLaunch::Cold, 1.35f) : B(TEXT("Patriot"), TEXT("Pac2"), EFLLaunch::Tube, 1.2f);
}
/** Where the barrel of a soldier's weapon ends, in the soldier's own size, for each way of holding it. */
inline FVector RifleTip(int32 Stance) { return Stance == Kneel ? FVector(82, 30, 98) : Stance == Prone ? FVector(85, 12, 35) : FVector(89, 28, 136); }
inline FVector LauncherTip(const FString& Team) { return Team == TEXT("Team_ru") ? FVector(107, 15, 77) : FVector(67, 39, 104); }
/** Some sounds have several recordings, name_1, name_2 and so on, so repeats don't sound identical. */
inline FString PickTake(const FString& Base)
{
	static const TMap<FString, int32> Takes = {{TEXT("gun_abrams"), 3}, {TEXT("gun_howitzer"), 3}, {TEXT("gun_apache"), 2}, {TEXT("gun_bradley"), 2}, {TEXT("mg_m240"), 2}, {TEXT("rifle_m16"), 2}, {TEXT("explosion"), 2}};
	const int32* N = Takes.Find(Base); return N ? FString::Printf(TEXT("%s_%d"), *Base, FMath::RandRange(1, *N)) : Base;
}
