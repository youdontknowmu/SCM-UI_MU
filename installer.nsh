; The uninstaller also runs, silently, each time a new version is installed: it must then keep everything
; (saved cards, current project, saved projects, PDFs, offset). Data is only removed when the person
; uninstalls SCMUI and answers Yes; No is the default.
!macro customUnInstall
  ${ifNot} ${Silent}
    MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 "Also delete all your SCMUI data (saved cards, projects, PDFs, settings)?$\r$\n$\r$\nChoose No to keep it." /SD IDNO IDNO label_keep_data
    RMDir /r "$APPDATA\SCMUI"
    label_keep_data:
  ${endIf}
!macroend
