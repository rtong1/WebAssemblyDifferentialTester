__attribute__((export_name("entry")))
int entry() {
    int x = 4;
    if (x > 2) {
        if (x < 10) {
            return 1;
        }
    }
    return 0;
}