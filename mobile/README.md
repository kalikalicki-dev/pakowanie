# Pakowanie — aplikacja na iPhone i Androida (Capacitor)

Ta sama aplikacja co `index.html` w korzeniu repo (PWA na GitHub Pages), opakowana w natywną powłokę.
Baza sprzętu jest pobierana z `dane/sprzet.json` na GitHubie (gałąź `main`), kopia trzymana lokalnie na offline;
edycja bazy nadal tylko na PC (`git push` = aktualizacja w telefonie po ⟳).

## Pierwszy raz (Mac)

1. Narzędzia: Node 20+ (`brew install node`), Xcode z App Store (+ `xcode-select --install`), CocoaPods (`brew install cocoapods`),
   Android Studio (SDK + emulator albo telefon z debugowaniem USB).
2. `cd mobile && npm install`
3. `npx cap add ios && npx cap add android` (katalogi `ios/` i `android/` są poza gitem — generowane).
4. Ikony: `npm i -D @capacitor/assets && npx capacitor-assets generate --iconBackgroundColor '#12161C'` po wrzuceniu
   `assets/icon.png` (1024×1024) — albo ręcznie w Xcode / Android Studio.

## Każda zmiana w index.html

```
npm run ios        # kopiuje www, cap sync, otwiera Xcode  -> Product ▸ Run / Archive
npm run android    # j.w., otwiera Android Studio          -> Run / Build ▸ Generate Signed Bundle
```

## Sklepy

- **iOS**: Xcode ▸ Signing & Capabilities: Team = konto Apple Developer, Bundle ID `pl.altercraft.pakowanie`;
  App Store Connect ▸ nowa aplikacja z tym Bundle ID; Xcode ▸ Product ▸ Archive ▸ Distribute ▸ App Store Connect ▸ TestFlight.
  Na własny telefon bez sklepu: podłączyć iPhone kablem, wybrać go jako cel, Run (profil deweloperski tworzy się sam).
- **Android**: Build ▸ Generate Signed Bundle (.aab) z własnym keystore (zachować plik i hasła!); Play Console ▸ Testy wewnętrzne.
  Na własny telefon bez sklepu: Build ▸ Build APK, przesłać plik na telefon i zainstalować.
