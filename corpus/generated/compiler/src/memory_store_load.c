__attribute__((export_name("entry")))
int entry() {
    int arr[3] = {10, 20, 30};
    arr[1] = arr[0] + arr[2];
    return arr[1];
}