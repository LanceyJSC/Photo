using UnrealBuildTool;

public class FrontlineCommand : ModuleRules
{
	public FrontlineCommand(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		CppStandard = CppStandardVersion.Cpp20;
		bUseUnity = false;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "Slate", "SlateCore", "AssetRegistry" });
		PrivateIncludePaths.Add(ModuleDirectory);
	}
}
