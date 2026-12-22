#pragma once
#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class AFLTable;

/** Menus, Kredits, the end turn button and messages. */
class SFLHud : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SFLHud) {}
		SLATE_ARGUMENT(TWeakObjectPtr<AFLTable>, Table)
	SLATE_END_ARGS()
	void Construct(const FArguments& Args);
private:
	TSharedRef<SWidget> Nations(bool bMine);
	TWeakObjectPtr<AFLTable> Table;
};
