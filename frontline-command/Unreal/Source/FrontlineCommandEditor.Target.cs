using UnrealBuildTool;

public class FrontlineCommandEditorTarget : TargetRules
{
	public FrontlineCommandEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("FrontlineCommand");
	}
}
