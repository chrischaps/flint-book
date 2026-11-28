@echo off
REM Build and publish the book. All the logic is in publish.sh (Flint #764).
REM The book is cloned at <flint>\docs\book; this uses that checkout's scripts\sh.cmd.
REM Usage: publish.bat [--skip-rustdoc] [--docs-repo <dir>]
call "%~dp0..\..\scripts\sh.cmd" "%~dp0publish.sh" --publish %*
