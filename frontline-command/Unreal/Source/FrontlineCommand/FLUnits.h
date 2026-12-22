#pragma once
#include "CoreMinimal.h"
#include "Rules/FLRules.h"

/** How a unit fights: which model rises from its card and what it sounds like. New cards that need
 *  something other than the default for their type get one line in the table below. */
enum class EFLMove : uint8 { Ground, Hover, Pass, Foot };
struct FFLFighter { const TCHAR* Model; const TCHAR* Fire; const TCHAR* Engine; EFLMove Move; int32 Shots; float Gap; FVector Muzzle; float Flash; };

inline FFLFighter FighterFor(const FL::FCard& C)
{
	static const TMap<FString, FFLFighter> Special = {
		{TEXT("us_abrams"), {TEXT("Abrams"), TEXT("gun_abrams"), TEXT("engine_tank_loop"), EFLMove::Ground, 1, 0.f, FVector(585, 0, 198), 1.f}},
		{TEXT("us_bradley"), {TEXT("Tank"), TEXT("gun_bradley"), TEXT("engine_tank_loop"), EFLMove::Ground, 5, .16f, FVector(640, 0, 200), .45f}},
		{TEXT("us_himars"), {TEXT("Launcher"), TEXT("rpg_fire"), TEXT("engine_tank_loop"), EFLMove::Ground, 3, .28f, FVector(100, 0, 330), .8f}},
		{TEXT("apache"), {TEXT("Helicopter"), TEXT("gun_apache"), TEXT("heli_oh58_loop"), EFLMove::Hover, 7, .11f, FVector(400, 0, 60), .4f}},
		{TEXT("ru_ka52"), {TEXT("Helicopter"), TEXT("gun_bradley"), TEXT("heli_oh58_loop"), EFLMove::Hover, 6, .13f, FVector(400, 0, 60), .4f}},
		{TEXT("cn_z10"), {TEXT("Helicopter"), TEXT("gun_bradley"), TEXT("heli_oh58_loop"), EFLMove::Hover, 6, .13f, FVector(400, 0, 60), .4f}},
		{TEXT("us_reaper"), {TEXT("Drone"), TEXT("rpg_fire"), TEXT(""), EFLMove::Pass, 1, 0.f, FVector(0, 0, -50), .5f}},
		{TEXT("cn_wingloong"), {TEXT("Drone"), TEXT("rpg_fire"), TEXT(""), EFLMove::Pass, 1, 0.f, FVector(0, 0, -50), .5f}},
		{TEXT("ru_lancet"), {TEXT("Drone"), TEXT("rpg_fire"), TEXT(""), EFLMove::Pass, 1, 0.f, FVector(0, 0, -50), .5f}},
		{TEXT("us_b1b"), {TEXT("Bomber"), TEXT("explosion"), TEXT("jet_f15_launch"), EFLMove::Pass, 5, .12f, FVector(0, 0, -120), .2f}},
		{TEXT("cn_h6k"), {TEXT("Bomber"), TEXT("explosion"), TEXT("jet_f15_launch"), EFLMove::Pass, 5, .12f, FVector(0, 0, -120), .2f}},
		{TEXT("us_f16"), {TEXT("Jet"), TEXT("rpg_fire"), TEXT("jet_f16_takeoff"), EFLMove::Pass, 1, 0.f, FVector(300, 0, -30), .6f}},
		{TEXT("us_f35"), {TEXT("Jet"), TEXT("rpg_fire"), TEXT("jet_f35_pass"), EFLMove::Pass, 1, 0.f, FVector(300, 0, -30), .6f}},
		{TEXT("uk_f35b"), {TEXT("Jet"), TEXT("rpg_fire"), TEXT("jet_f35c_pass"), EFLMove::Pass, 1, 0.f, FVector(300, 0, -30), .6f}},
		{TEXT("uk_m270"), {TEXT("Launcher"), TEXT("rpg_fire"), TEXT("engine_tank_loop"), EFLMove::Ground, 3, .28f, FVector(100, 0, 330), .8f}},
		{TEXT("ru_tos"), {TEXT("Launcher"), TEXT("rpg_fire"), TEXT("engine_tank_loop"), EFLMove::Ground, 4, .22f, FVector(100, 0, 330), .8f}},
		{TEXT("cn_phl16"), {TEXT("Launcher"), TEXT("rpg_fire"), TEXT("engine_tank_loop"), EFLMove::Ground, 3, .28f, FVector(100, 0, 330), .8f}},
	};
	if (const FFLFighter* F = Special.Find(UTF8_TO_TCHAR(C.Art))) return *F;
	switch (C.Type)
	{
	case FL::EType::Tank: return {TEXT("Tank"), TEXT("gun_abrams"), TEXT("engine_leopard2"), EFLMove::Ground, 1, 0.f, FVector(643, 0, 205), 1.f};
	case FL::EType::Artillery: return {TEXT("Howitzer"), TEXT("gun_howitzer"), TEXT("engine_tank_loop"), EFLMove::Ground, 1, 0.f, FVector(740, 0, 520), 1.15f};
	case FL::EType::Fighter: return {TEXT("Jet"), TEXT("rpg_fire"), TEXT("jet_f15_launch"), EFLMove::Pass, 1, 0.f, FVector(300, 0, -30), .6f};
	case FL::EType::Bomber: return {TEXT("Jet"), TEXT("rpg_fire"), TEXT("jet_f35c_pass"), EFLMove::Pass, 2, .2f, FVector(300, 0, -30), .6f};
	default: return {TEXT(""), TEXT("mg_m240"), TEXT(""), EFLMove::Foot, 7, .10f, FVector(0, 0, 40), .28f};
	}
}
/** Some sounds have several recordings, name_1, name_2 and so on, so repeats don't sound identical. */
inline FString PickTake(const FString& Base)
{
	static const TMap<FString, int32> Takes = {{TEXT("gun_abrams"), 3}, {TEXT("gun_howitzer"), 3}, {TEXT("gun_apache"), 2}, {TEXT("gun_bradley"), 2}, {TEXT("mg_m240"), 2}, {TEXT("rifle_m16"), 2}, {TEXT("explosion"), 2}};
	const int32* N = Takes.Find(Base); return N ? FString::Printf(TEXT("%s_%d"), *Base, FMath::RandRange(1, *N)) : Base;
}
